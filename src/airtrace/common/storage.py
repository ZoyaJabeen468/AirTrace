"""Storage layer: one small interface, several backends.

Every job writes through `Storage.write(path, data)` and never knows *where* the
data really goes:

* `LocalStorage`: the `data/` folder on your laptop (development)
* `HFStorage`: a Hugging Face Hub dataset repo (the zero-cost cloud lake)
* later, a GCS backend would only need this same interface

Interview point: this is the **adapter pattern**. Swapping the storage vendor
is a config change (`STORAGE_BACKEND`), not a rewrite, which avoids vendor lock-in.

Hugging Face note: each upload is a git commit. Writes are therefore *buffered*
and sent as **one commit per run** in `flush()`. That's faster, and the lake
history then reads like a log of pipeline runs.
"""

from __future__ import annotations

import io
from abc import ABC, abstractmethod
from pathlib import Path, PurePosixPath

from airtrace.common.config import ConfigError, Settings


def _clean(path: str) -> str:
    """Normalise a lake path and refuse anything that could escape the lake root."""
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(f"Invalid lake path: {path!r}")
    return p.as_posix()


class Storage(ABC):
    name = "abstract"

    @abstractmethod
    def write(self, path: str, data: bytes) -> None: ...

    @abstractmethod
    def exists(self, path: str) -> bool: ...

    @abstractmethod
    def list(self, prefix: str) -> set[str]:
        """All file paths under `prefix` (used to skip work that's already done)."""

    def flush(self, message: str) -> None:  # noqa: B027 - optional hook
        """Persist buffered writes. A no-op for backends that write immediately."""

    def describe(self) -> str:
        return self.name


class LocalStorage(Storage):
    name = "local"

    def __init__(self, root: Path):
        self.root = Path(root)

    def write(self, path: str, data: bytes) -> None:
        target = self.root / _clean(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(target)  # atomic: readers never see a half-written file

    def exists(self, path: str) -> bool:
        return (self.root / _clean(path)).exists()

    def list(self, prefix: str) -> set[str]:
        base = self.root / _clean(prefix)
        if not base.exists():
            return set()
        return {
            f.relative_to(self.root).as_posix()
            for f in base.rglob("*")
            if f.is_file() and not f.name.endswith(".tmp")
        }

    def describe(self) -> str:
        return f"local:{self.root}"


class HFStorage(Storage):
    """Buffered writer to a Hugging Face dataset repo (one commit per flush)."""

    name = "hf"

    def __init__(self, repo_id: str, token: str, api=None, private: bool = True):
        if api is None:
            from huggingface_hub import HfApi

            api = HfApi(token=token)
        self.api = api
        self.repo_id = repo_id
        self._pending: dict[str, bytes] = {}
        self.api.create_repo(repo_id, repo_type="dataset", private=private, exist_ok=True)

    def write(self, path: str, data: bytes) -> None:
        self._pending[_clean(path)] = data

    def exists(self, path: str) -> bool:
        path = _clean(path)
        if path in self._pending:
            return True
        return bool(self.api.file_exists(self.repo_id, path, repo_type="dataset"))

    def list(self, prefix: str) -> set[str]:
        prefix = _clean(prefix).rstrip("/") + "/"
        remote = self.api.list_repo_files(self.repo_id, repo_type="dataset")
        return {f for f in remote if f.startswith(prefix)} | {
            f for f in self._pending if f.startswith(prefix)
        }

    def flush(self, message: str) -> None:
        if not self._pending:
            return
        from huggingface_hub import CommitOperationAdd

        operations = [
            CommitOperationAdd(path_in_repo=path, path_or_fileobj=io.BytesIO(data))
            for path, data in sorted(self._pending.items())
        ]
        self.api.create_commit(
            repo_id=self.repo_id,
            repo_type="dataset",
            operations=operations,
            commit_message=message,
        )
        self._pending.clear()

    def describe(self) -> str:
        return f"hf:{self.repo_id}"


def get_storage(settings: Settings, backend: str | None = None) -> Storage:
    backend = (backend or settings.storage_backend).lower()
    if backend == "local":
        return LocalStorage(settings.data_dir)
    if backend == "hf":
        return HFStorage(settings.require("hf_dataset_repo"), settings.require("hf_token"))
    raise ConfigError(f"Storage backend {backend!r} is not implemented yet")
