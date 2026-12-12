"""Tests for the collectors and the ingestion runner, using fake HTTP responses.

No network: a FakeSession answers like the real APIs. The tests are fast and
deterministic, and they never use real keys.
"""

import gzip
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from airtrace.common.config import Settings, load_cities
from airtrace.common.storage import LocalStorage
from airtrace.ingestion import run as runner
from airtrace.ingestion.base import Context, RawFile
from airtrace.ingestion.firms import collect_fires
from airtrace.ingestion.http import redact
from airtrace.ingestion.open_meteo import collect_air_quality
from airtrace.ingestion.openaq import active_pm25_sensors, collect_openaq

NOW = datetime(2026, 12, 11, 15, 0, 0, tzinfo=UTC)
FIRMS_KEY = "firms-secret-123"


class FakeResponse:
    def __init__(self, body=None, text=None, status=200, headers=None):
        self._body, self.status_code, self.headers = body, status, headers or {}
        self.text = text if text is not None else json.dumps(body)
        self.content = self.text.encode()

    def json(self):
        return self._body if self._body is not None else json.loads(self.text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, handler):
        self.handler, self.calls = handler, []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, params, headers))
        return self.handler(url, params or {})


def make_ctx(handler, tmp_path: Path) -> Context:
    settings = Settings(
        firms_map_key=FIRMS_KEY,
        openaq_api_key="openaq-secret",
        hf_token=None,
        hf_dataset_repo=None,
        storage_backend="local",
        gcp_project_id=None,
        data_dir=tmp_path,
    )
    return Context(settings=settings, cities=load_cities(), session=FakeSession(handler), now=NOW)


# ---------- Open-Meteo ----------


def test_air_quality_one_request_for_all_cities(tmp_path):
    def handler(url, params):
        n = len(params["latitude"].split(","))
        return FakeResponse([{"hourly": {"time": ["t1", "t2"], "pm2_5": [1, 2]}}] * n)

    ctx = make_ctx(handler, tmp_path)
    [raw] = collect_air_quality(ctx)
    assert len(ctx.session.calls) == 1
    doc = json.loads(raw.data)
    assert doc["_meta"]["request"]["city_codes"][1] == "LHE"  # order is preserved
    assert len(doc["response"]) == 20 and raw.records == 40
    assert doc["_meta"]["fetched_at"] == NOW.isoformat()


# ---------- FIRMS ----------

FIRMS_CSV = "latitude,longitude,acq_date,frp\n31.0,74.0,2026-12-11,5.2\n30.9,74.1,2026-12-11,3.1\n"


def test_firms_collects_every_satellite_and_keeps_bytes(tmp_path):
    ctx = make_ctx(lambda url, p: FakeResponse(text=FIRMS_CSV), tmp_path)
    files = collect_fires(ctx)
    assert [f.name for f in files] == [
        "VIIRS_NOAA20_NRT",
        "VIIRS_NOAA21_NRT",
        "VIIRS_SNPP_NRT",
        "MODIS_NRT",
    ]
    assert files[0].data == FIRMS_CSV.encode() and files[0].records == 2


def test_firms_rejects_error_text_sent_with_status_200(tmp_path):
    ctx = make_ctx(lambda url, p: FakeResponse(text="Invalid MAP_KEY."), tmp_path)
    with pytest.raises(RuntimeError, match="unexpected FIRMS response"):
        collect_fires(ctx)


# ---------- OpenAQ ----------

LOCATIONS = [
    {  # active, has PM2.5
        "id": 1,
        "datetimeLast": {"utc": "2026-12-11T14:00:00Z"},
        "sensors": [
            {"id": 11, "parameter": {"name": "pm25"}},
            {"id": 12, "parameter": {"name": "pm10"}},
        ],
    },
    {  # stale: last report 2025
        "id": 2,
        "datetimeLast": {"utc": "2025-01-01T00:00:00Z"},
        "sensors": [{"id": 21, "parameter": {"name": "pm25"}}],
    },
]


def test_only_active_pm25_sensors_are_selected():
    assert active_pm25_sensors(LOCATIONS, NOW) == [{"sensor_id": 11, "location_id": 1}]


def test_new_snake_case_location_fields_are_understood():
    # OpenAQ renamed datetimeLast -> datetime_last on 12 Dec 2026
    renamed = [
        {k.replace("datetimeLast", "datetime_last"): v for k, v in loc.items()} for loc in LOCATIONS
    ]
    assert active_pm25_sensors(renamed, NOW) == [{"sensor_id": 11, "location_id": 1}]


def test_openaq_fails_loudly_when_no_sensor_looks_active(tmp_path):
    def handler(url, params):
        # locations without any "last reported" field: the shape of an unknown API change
        return FakeResponse({"results": [{"id": 9, "sensors": [{"id": 1}]}]})

    with pytest.raises(RuntimeError, match="0 active PM2.5 sensors"):
        collect_openaq(make_ctx(handler, tmp_path), pause_s=0, retry_wait_s=0)


def test_openaq_one_bad_sensor_does_not_fail_the_run(tmp_path):
    locations = LOCATIONS + [
        {
            "id": 3,
            "datetimeLast": {"utc": "2026-12-11T13:00:00Z"},
            "sensors": [{"id": 31, "parameter": {"name": "pm25"}}],
        }
    ]

    def handler(url, params):
        if url.endswith("/locations"):
            return FakeResponse({"results": locations})
        if "/sensors/31/" in url:
            return FakeResponse({"error": "boom"}, status=500)
        return FakeResponse({"results": [{"value": 80}, {"value": 95}]})

    ctx = make_ctx(handler, tmp_path)
    locs, hours = collect_openaq(ctx, pause_s=0, retry_wait_s=0)
    assert locs.records == 3
    assert hours.records == 2 and hours.meta == {
        "sensors": 2,
        "sensors_failed": 1,
        "sensors_skipped": 0,
    }
    assert all(h == {"X-API-Key": "openaq-secret"} for _, _, h in ctx.session.calls)


# ---------- runner ----------


def test_run_writes_partitioned_gzip_files_and_manifest(tmp_path):
    def ok(ctx):
        return [RawFile(name="air_quality", ext="json", data=b'{"x":1}', records=5)]

    def broken(ctx):
        raise RuntimeError(f"timeout calling https://firms/api/{FIRMS_KEY}/x")

    ctx = make_ctx(lambda u, p: None, tmp_path)
    storage = LocalStorage(tmp_path)
    manifest = runner.run(["good", "bad"], storage, ctx, collectors={"good": ok, "bad": broken})

    path = tmp_path / "bronze/good/ingest_date=2026-12-11/air_quality__20261211T150000Z.json.gz"
    assert gzip.decompress(path.read_bytes()) == b'{"x":1}'  # raw bytes unchanged

    assert manifest["status"] == "partial_failure"
    good, bad = manifest["sources"]
    assert good["status"] == "ok" and good["files"][0]["records"] == 5
    assert bad["status"] == "failed"
    assert FIRMS_KEY not in bad["error"] and "***" in bad["error"]  # secret redacted

    saved = tmp_path / "bronze/_runs/ingest_date=2026-12-11/run__20261211T150000Z.json"
    assert json.loads(saved.read_text())["run_id"] == "20261211T150000Z"


def test_redact_handles_missing_secrets():
    assert redact("key=abc", ["abc", None, ""]) == "key=***"


def test_openaq_stops_at_time_budget(tmp_path):
    def handler(url, params):
        if url.endswith("/locations"):
            return FakeResponse({"results": LOCATIONS})
        return FakeResponse({"results": [{"value": 1}]})

    ctx = make_ctx(handler, tmp_path)
    _, hours = collect_openaq(ctx, pause_s=0, time_budget_s=-1)
    assert hours.meta["sensors_skipped"] == 1 and hours.records == 0


def test_openaq_second_pass_recovers_temporary_failure(tmp_path):
    calls = {"n": 0}

    def handler(url, params):
        if url.endswith("/locations"):
            return FakeResponse({"results": LOCATIONS})
        calls["n"] += 1
        if calls["n"] == 1:
            return FakeResponse({"error": "rate limited"}, status=429)
        return FakeResponse({"results": [{"value": 1}, {"value": 2}]})

    ctx = make_ctx(handler, tmp_path)
    _, hours = collect_openaq(ctx, pause_s=0, retry_wait_s=0)
    assert hours.meta["sensors_failed"] == 0 and hours.records == 2
    doc = json.loads(hours.data)
    assert doc["response"][0]["retried"] is True


def test_partial_failure_exit_code():
    from airtrace.ingestion.run import exit_code

    def m(*statuses):
        return {"sources": [{"source": f"s{i}", "status": st} for i, st in enumerate(statuses)]}

    assert exit_code(m("ok", "ok")) == 0
    assert exit_code(m("ok", "failed")) == 1  # strict by default
    assert exit_code(m("ok", "failed"), allow_partial=True) == 0  # one API down: go on
    assert exit_code(m("failed", "failed"), allow_partial=True) == 1  # nothing worked
