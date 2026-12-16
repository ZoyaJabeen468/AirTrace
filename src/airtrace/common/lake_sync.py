"""Copy lake folders between Hugging Face and a local `data/` directory.

    python -m airtrace.common.lake_sync pull bronze    # HF -> data/bronze (only new files)
    python -m airtrace.common.lake_sync push silver    # data/silver -> HF (replaces silver/)
    python -m airtrace.common.lake_sync compact lake    # squash the repo history (Fix 5)

Spark processes local files, so a Silver build is three steps:
pull Bronze → run Spark locally → push Silver. On GitHub Actions the same
three steps run on a fresh machine every day.

`push runs` and `push forecast` are different: run records and issued forecasts only
ever get added (a forecast must never be rewritten after the fact), so nothing is deleted.

`push` **replaces** the whole layer in one commit. Silver is rebuilt in full
from Bronze each time, so the old files must go, otherwise stale partitions
would linger. One commit means readers never see half-old, half-new data.
"""

from __future__ import annotations

import argparse
import sys
import time

from airtrace.common.config import get_settings
from airtrace.common.logging import get_logger

log = get_logger("lake_sync")
LAYERS = ("bronze", "silver", "gold", "runs", "forecast", "alerts")
APPEND_ONLY = {"runs", "forecast", "alerts"}  # history: add new files, never delete old ones


def pull(layer: str) -> None:
    from huggingface_hub import snapshot_download

    s = get_settings()
    for attempt in range(1, 5):  # downloads resume, so retrying is cheap
        try:
            snapshot_download(
                repo_id=s.require("hf_dataset_repo"),
                repo_type="dataset",
                allow_patterns=[f"{layer}/**"],
                local_dir=s.data_dir,
                token=s.require("hf_token"),
            )
            break
        except Exception as exc:
            if attempt == 4:
                raise
            log.warning("Pull attempt %d failed (%s); retrying", attempt, type(exc).__name__)
            time.sleep(10 * attempt)
    n = sum(1 for p in (s.data_dir / layer).rglob("*") if p.is_file())
    log.info("Pulled %s: %d files in %s", layer, n, s.data_dir / layer)


def push(layer: str, message: str | None = None) -> None:
    from huggingface_hub import HfApi

    s = get_settings()
    folder = s.data_dir / layer
    if not folder.exists():
        raise SystemExit(f"Nothing to push: {folder} does not exist")
    HfApi(token=s.require("hf_token")).upload_folder(
        repo_id=s.require("hf_dataset_repo"),
        repo_type="dataset",
        folder_path=folder,
        path_in_repo=layer,
        # remove old files of this layer in the same commit (except append-only history)
        delete_patterns=None if layer in APPEND_ONLY else "**",
        ignore_patterns=["*.crc", "_SUCCESS", "*.tmp"],  # Spark's bookkeeping files
        commit_message=message
        or (f"{layer}: add records" if layer in APPEND_ONLY else f"{layer}: full rebuild"),
    )
    log.info("Pushed %s from %s", layer, folder)


def compact(repo: str, token: str) -> None:
    """Squash the repo's history into one commit (Fix 5).

    Every run adds a commit, and the Hub keeps every old file version: the lake used 1.7 GB
    of storage for 356 MB of current files after 5 days. Bronze, run records and forecasts
    are append-only, so the current files already hold everything; Silver can be rebuilt
    from Bronze. Squashing drops the old versions. Tags keep the commits they point to.
    Only run while no other job writes the repo (the `lake-writer` concurrency group).
    """
    from huggingface_hub import HfApi

    api = HfApi(token=token)
    before = api.dataset_info(repo).used_storage
    api.super_squash_history(repo_id=repo, repo_type="dataset",
                             commit_message="Squash history (weekly compaction)")  # fmt: skip
    log.info("Squashed %s history (storage before: %.0f MB; the Hub frees it within hours)",
             repo, (before or 0) / 1e6)  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["pull", "push", "compact"])
    parser.add_argument("layer", choices=[*LAYERS, "lake", "open"])
    args = parser.parse_args(argv)
    if args.action == "compact":
        import os

        s = get_settings()
        if args.layer == "open":
            repo = os.environ.get("HF_OPEN_REPO", "").strip()
            if not repo:
                log.warning("HF_OPEN_REPO is not set: nothing to compact")
                return 99
        else:
            repo = s.require("hf_dataset_repo")
        compact(repo, s.require("hf_token"))
        return 0
    if args.layer not in LAYERS:
        parser.error(f"{args.action} needs a layer: {', '.join(LAYERS)}")
    (pull if args.action == "pull" else push)(args.layer)
    return 0


if __name__ == "__main__":
    sys.exit(main())
