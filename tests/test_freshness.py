"""Fix 5: the freshness check on a fake published dataset."""

from __future__ import annotations

import io
import json
from datetime import UTC, datetime, timedelta

import pandas as pd

from airtrace.orchestration import freshness as fr

NOW = datetime(2026, 12, 16, 12, tzinfo=UTC)


def published(published_h=3, cams_h=4, sensor_h=5, fire_h=9, active=100, quiet=10):
    def ts(h):
        return pd.Timestamp(NOW - timedelta(hours=h))

    files = {
        "metadata.json": json.dumps({"refreshed_at_utc": ts(published_h).isoformat()}).encode()
    }

    def pq(df):
        buf = io.BytesIO()
        df.to_parquet(buf)
        return buf.getvalue()

    files["city_hourly.parquet"] = pq(
        pd.DataFrame({"ts_utc": [ts(cams_h), ts(cams_h - 2)], "pm25": [50.0, None]})
    )
    last = [ts(sensor_h)] * active + [ts(24 * 3)] * quiet + [ts(24 * 30)] * 5
    files["sensors.parquet"] = pq(pd.DataFrame({"last_hour_utc": last}))
    files["fires_recent.parquet"] = pq(pd.DataFrame({"acq_ts_utc": [ts(fire_h)]}))
    return files.__getitem__


def by_name(checks):
    return {c.name: c for c in checks}


def test_everything_fresh():
    checks = fr.run_checks(published(), NOW)
    assert all(c.ok for c in checks)
    assert by_name(checks)["cams"].age_hours == 4  # the future hour without pm25 is ignored


def test_missed_runs_are_stale():
    assert not by_name(fr.run_checks(published(published_h=30), NOW))["published"].ok


def test_a_silent_source_is_caught_even_when_published_on_time():
    c = by_name(fr.run_checks(published(sensor_h=40), NOW))
    assert c["published"].ok and not c["openaq"].ok


def test_most_sensors_going_quiet_is_caught():
    c = by_name(fr.run_checks(published(active=10, quiet=90), NOW))["openaq_sensors"]
    assert not c.ok and "10 of 100" in c.note


def test_report_lists_stale_checks():
    md = fr.report(fr.run_checks(published(fire_h=100), NOW), "test")
    assert "1 check(s) stale" in md and "❌" in md
