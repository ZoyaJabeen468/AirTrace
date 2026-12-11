"""Tests for the historical backfill: chunk planning, resuming and failures."""

import gzip
import json
from datetime import UTC, date, datetime

from airtrace.common.config import Settings, load_cities
from airtrace.common.storage import LocalStorage
from airtrace.ingestion.backfill import Chunk, firms_ranges, quarters, run_backfill, windows
from airtrace.ingestion.base import Context, RawFile

D = date.fromisoformat


def make_ctx(tmp_path):
    settings = Settings("firms-key", "oaq-key", None, None, "local", None, tmp_path)
    return Context(settings, load_cities(), session=None, now=datetime(2026, 12, 11, tzinfo=UTC))


# ---------- date splitting ----------


def test_quarters_align_to_calendar():
    assert quarters(D("2022-08-04"), D("2023-01-15")) == [
        (D("2022-08-04"), D("2022-09-30")),
        (D("2022-10-01"), D("2022-12-31")),
        (D("2023-01-01"), D("2023-01-15")),
    ]


def test_windows_cover_every_day_exactly_once():
    w = windows(D("2024-02-26"), D("2024-03-08"), 5)  # crosses a leap day
    assert w[0] == (D("2024-02-26"), D("2024-03-01"))
    assert w[-1] == (D("2024-03-07"), D("2024-03-08"))
    days = sum((b - a).days + 1 for a, b in w)
    assert days == (D("2024-03-08") - D("2024-02-26")).days + 1


# ---------- FIRMS archive selection ----------

AVAIL = {
    "VIIRS_NOAA20_SP": (D("2018-04-01"), D("2026-08-31")),
    "VIIRS_NOAA20_NRT": (D("2026-09-01"), D("2026-12-11")),
    "VIIRS_NOAA21_SP": (D("2023-03-01"), D("2026-08-31")),
    "VIIRS_NOAA21_NRT": (D("2024-01-17"), D("2026-12-11")),  # overlaps SP
}


def test_firms_uses_sp_then_nrt_without_overlap():
    r = firms_ranges(AVAIL, "VIIRS_NOAA21", D("2022-08-04"), D("2026-12-10"))
    assert r == [
        ("VIIRS_NOAA21_SP", D("2023-03-01"), D("2026-08-31")),  # starts when the satellite did
        ("VIIRS_NOAA21_NRT", D("2026-09-01"), D("2026-12-10")),  # NRT only after SP ends
    ]


def test_firms_unknown_instrument_gives_nothing():
    assert firms_ranges(AVAIL, "MODIS", D("2022-08-04"), D("2026-12-10")) == []


# ---------- runner ----------


def chunk(i, fail=False):
    def fetch():
        if fail:
            raise RuntimeError("HTTP 500 at https://api/firms-key/x")
        return RawFile(name="x", ext="csv", data=f"row{i}".encode(), records=1)

    return Chunk(
        source="firms", path=f"bronze/firms_history/c{i}.csv.gz", label=f"c{i}", fetch=fetch
    )


def test_backfill_writes_chunks_and_manifest(tmp_path):
    storage = LocalStorage(tmp_path)
    m = run_backfill([chunk(1), chunk(2)], storage, make_ctx(tmp_path), pause={})
    assert m["fetched"] == 2 and m["failed"] == 0 and m["records"] == 2
    assert gzip.decompress((tmp_path / "bronze/firms_history/c1.csv.gz").read_bytes()) == b"row1"
    saved = json.loads((tmp_path / f"bronze/_backfills/backfill__{m['run_id']}.json").read_text())
    assert saved["planned"] == 2


def test_backfill_resumes_and_skips_existing(tmp_path):
    storage = LocalStorage(tmp_path)
    run_backfill([chunk(1)], storage, make_ctx(tmp_path), pause={})
    m = run_backfill([chunk(1), chunk(2)], storage, make_ctx(tmp_path), pause={})
    assert m["skipped_existing"] == 1 and m["fetched"] == 1


def test_backfill_failure_is_recorded_redacted_and_retried_next_time(tmp_path):
    storage = LocalStorage(tmp_path)
    m = run_backfill([chunk(1), chunk(2, fail=True)], storage, make_ctx(tmp_path), pause={})
    assert m["fetched"] == 1 and m["failed"] == 1
    assert "firms-key" not in m["failures"][0]["error"]
    # next run: the failed chunk isn't in the lake, so it's attempted again
    m2 = run_backfill([chunk(1), chunk(2)], storage, make_ctx(tmp_path), pause={})
    assert m2["skipped_existing"] == 1 and m2["fetched"] == 1


def test_local_storage_list(tmp_path):
    storage = LocalStorage(tmp_path)
    storage.write("bronze/a/x.gz", b"1")
    storage.write("bronze/a/sub/y.gz", b"2")
    storage.write("bronze/b/z.gz", b"3")
    assert storage.list("bronze/a") == {"bronze/a/x.gz", "bronze/a/sub/y.gz"}
    assert storage.list("bronze/missing") == set()
