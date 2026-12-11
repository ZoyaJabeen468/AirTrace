"""Tests for the storage layer (local backend + HF backend with a fake API)."""

import pytest

from airtrace.common.storage import HFStorage, LocalStorage


def test_local_write_and_exists(tmp_path):
    storage = LocalStorage(tmp_path)
    storage.write("bronze/x/ingest_date=2026-12-11/a.json.gz", b"data")
    assert storage.exists("bronze/x/ingest_date=2026-12-11/a.json.gz")
    assert (tmp_path / "bronze/x/ingest_date=2026-12-11/a.json.gz").read_bytes() == b"data"
    assert not list(tmp_path.rglob("*.tmp"))  # atomic write leaves no temp files


@pytest.mark.parametrize("bad", ["../escape.txt", "/abs/path", "a/../../b", ""])
def test_rejects_paths_outside_lake(tmp_path, bad):
    with pytest.raises(ValueError):
        LocalStorage(tmp_path).write(bad, b"x")


class FakeHfApi:
    def __init__(self):
        self.repos, self.commits = [], []

    def create_repo(self, repo_id, **kwargs):
        self.repos.append((repo_id, kwargs))

    def create_commit(self, **kwargs):
        self.commits.append(kwargs)

    def file_exists(self, repo_id, path, repo_type):
        return False


def test_hf_storage_buffers_writes_into_one_commit():
    api = FakeHfApi()
    storage = HFStorage("user/lake", token="t", api=api)
    assert api.repos[0][1]["repo_type"] == "dataset" and api.repos[0][1]["private"] is True

    storage.write("bronze/a.gz", b"1")
    storage.write("bronze/b.gz", b"2")
    assert api.commits == []  # nothing uploaded until flush
    assert storage.exists("bronze/a.gz")

    storage.flush("run 1")
    assert len(api.commits) == 1
    commit = api.commits[0]
    assert commit["commit_message"] == "run 1"
    assert [op.path_in_repo for op in commit["operations"]] == ["bronze/a.gz", "bronze/b.gz"]

    storage.flush("nothing pending")
    assert len(api.commits) == 1  # empty flush makes no commit
