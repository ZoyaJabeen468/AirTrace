"""Tests for the BigQuery loader (Module 4). No Google account needed: a fake client."""

import sys
import types
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from airtrace.warehouse import load_bq


def write_partitioned(root: Path):
    for year, n in ((2024, 3), (2025, 2)):
        d = root / "air_quality_hourly" / f"year={year}"
        d.mkdir(parents=True)
        pq.write_table(
            pa.table({"city_code": ["LHE"] * n, "pm2_5": [1.0] * n}), d / "part-0.parquet"
        )
    (root / "air_quality_hourly" / "_SUCCESS").write_text("")  # Spark marker file


def test_combine_parquet_merges_partitions_and_skips_markers(tmp_path):
    write_partitioned(tmp_path)
    out = tmp_path / "one.parquet"
    assert load_bq.combine_parquet(tmp_path / "air_quality_hourly", out) == 5
    table = pq.read_table(out)
    assert table.num_rows == 5 and table.column_names == ["city_code", "pm2_5"]


def test_combine_parquet_writes_microsecond_timestamps(tmp_path):
    d = tmp_path / "t"
    d.mkdir()
    ts = pa.array([1_700_000_000_123_456_789], type=pa.timestamp("ns", tz="UTC"))
    pq.write_table(pa.table({"ts_utc": ts}), d / "part-0.parquet")
    out = tmp_path / "one.parquet"
    load_bq.combine_parquet(d, out)
    assert pq.read_schema(out).field("ts_utc").type == pa.timestamp("us", tz="UTC")


class FakeJob:
    def result(self):
        return None


class FakeClient:
    project = "demo-project"

    def __init__(self):
        self.loads = []

    def load_table_from_file(self, f, table_id, job_config):
        self.loads.append((table_id, len(f.read()), job_config))
        return FakeJob()


@pytest.fixture
def fake_bigquery(monkeypatch):
    """A stand-in for google.cloud.bigquery with just the names the loader uses."""
    bq = types.SimpleNamespace(
        LoadJobConfig=lambda **kw: kw,
        SourceFormat=types.SimpleNamespace(PARQUET="PARQUET"),
        WriteDisposition=types.SimpleNamespace(WRITE_TRUNCATE="WRITE_TRUNCATE"),
    )
    cloud = types.ModuleType("google.cloud")
    cloud.bigquery = bq
    monkeypatch.setitem(sys.modules, "google.cloud", cloud)
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery", bq)
    return bq


def test_load_table_replaces_the_table_in_one_job(tmp_path, fake_bigquery):
    write_partitioned(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    client = FakeClient()
    assert load_bq.load_table(client, tmp_path, "air_quality_hourly", work) == 5
    (table_id, size, cfg) = client.loads[0]
    assert table_id == "demo-project.airtrace_silver.air_quality_hourly"
    assert size > 0 and cfg["write_disposition"] == "WRITE_TRUNCATE"
    assert not list(work.iterdir())  # temporary file cleaned up


def test_missing_silver_table_fails_before_contacting_google(tmp_path, monkeypatch):
    monkeypatch.setenv("AIRTRACE_DATA_DIR", str(tmp_path))
    assert load_bq.main(["--tables", "fires"]) == 1
