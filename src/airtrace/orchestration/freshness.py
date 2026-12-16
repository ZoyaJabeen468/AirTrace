"""Is the published data fresh? (Fix 5)

    python -m airtrace.orchestration.freshness           # check the public open dataset
    python -m airtrace.orchestration.freshness --local   # check data/open on this machine

Reads only what the public sees (the open dataset), so it needs no secrets and catches
every way data can go stale: the pipeline not running, running but failing to publish,
or publishing while one source has quietly stopped (e.g. OpenAQ returning nothing).

Exit code 0 = all fresh, 1 = something is stale. Writes freshness.md (a table for a
GitHub issue) and freshness.json. The `freshness.yml` workflow runs it every 3 hours and
opens, updates or closes a GitHub issue labelled `stale-data`.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd

from airtrace.common.config import get_settings
from airtrace.common.logging import get_logger

log = get_logger("freshness")

DEFAULT_REPO = "ZoyaJabeen/airtrace-open"

# Limits, with the reason for each (the pipeline runs at 03:15 and 15:15 UTC).
LIMITS = {
    # two missed runs in a row (one failed run is already e-mailed by GitHub)
    "published": timedelta(hours=26),
    # newest model hour; Open-Meteo serves the current hour, collection lag < 12 h
    "cams": timedelta(hours=18),
    # newest ground-sensor reading; OpenAQ reports within ~2 h
    "openaq": timedelta(hours=18),
    # newest satellite fire; several passes a day, but quiet days happen
    "firms": timedelta(hours=72),
}
MIN_SENSOR_SHARE = 0.5  # sensors reporting in the last 24 h vs. those of the last 7 days


@dataclass
class Check:
    name: str
    what: str
    newest_utc: str | None
    age_hours: float | None
    limit_hours: float | None
    ok: bool
    note: str = ""


def age_check(name: str, what: str, newest, now: datetime) -> Check:
    limit = LIMITS[name]
    if newest is None or pd.isna(newest):
        return Check(name, what, None, None, limit.total_seconds() / 3600, False, "no data")
    newest = pd.Timestamp(newest)
    newest = newest.tz_localize("UTC") if newest.tzinfo is None else newest.tz_convert("UTC")
    age = now - newest.to_pydatetime()
    return Check(
        name, what, newest.isoformat(timespec="minutes"),
        round(age.total_seconds() / 3600, 1), limit.total_seconds() / 3600, age <= limit,
    )  # fmt: skip


def sensor_share_check(sensors: pd.DataFrame, now: datetime) -> Check:
    last = pd.to_datetime(sensors["last_hour_utc"], utc=True)
    recent = int((last >= now - timedelta(hours=24)).sum())
    week = int((last >= now - timedelta(days=7)).sum())
    share = recent / week if week else 0.0
    return Check(
        "openaq_sensors", "Ground sensors reporting in the last 24 h (vs. last 7 days)",
        None, None, None, share >= MIN_SENSOR_SHARE,
        f"{recent} of {week} ({share:.0%}); alert below {MIN_SENSOR_SHARE:.0%}",
    )  # fmt: skip


def run_checks(read, now: datetime | None = None) -> list[Check]:
    """`read(name)` returns a published file's bytes (metadata.json, *.parquet)."""
    now = now or datetime.now(UTC)
    meta = json.loads(read("metadata.json"))
    checks = [age_check("published", "Open dataset last published", meta["refreshed_at_utc"], now)]

    hourly = pd.read_parquet(io.BytesIO(read("city_hourly.parquet")), columns=["ts_utc", "pm25"])
    cams = hourly.loc[hourly["pm25"].notna(), "ts_utc"].max()
    checks.append(age_check("cams", "Newest CAMS model hour (air quality)", cams, now))

    sensors = pd.read_parquet(io.BytesIO(read("sensors.parquet")))
    newest = pd.to_datetime(sensors["last_hour_utc"], utc=True).max()
    checks.append(age_check("openaq", "Newest ground-sensor reading (OpenAQ)", newest, now))
    checks.append(sensor_share_check(sensors, now))

    fires = pd.read_parquet(io.BytesIO(read("fires_recent.parquet")), columns=["acq_ts_utc"])
    checks.append(age_check("firms", "Newest satellite fire detection (NASA FIRMS)",
                            fires["acq_ts_utc"].max() if len(fires) else None, now))  # fmt: skip
    return checks


def report(checks: list[Check], source: str) -> str:
    stale = [c for c in checks if not c.ok]
    head = (
        f"**{len(stale)} check(s) stale** in `{source}`." if stale else f"All fresh in `{source}`."
    )
    lines = [
        head,
        "",
        "| Check | Newest (UTC) | Age (h) | Limit (h) | OK | Note |",
        "|---|---|---|---|---|---|",
    ]

    def show(x):
        return "–" if x is None else x

    for c in checks:
        ok = "✅" if c.ok else "❌"
        lines.append(
            f"| {c.what} | {show(c.newest_utc)} | {show(c.age_hours)} "
            f"| {show(c.limit_hours)} | {ok} | {c.note} |"
        )
    lines += [
        "",
        f"Checked {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `airtrace.orchestration.freshness`.",
    ]
    return "\n".join(lines) + "\n"


def http_reader(repo: str):
    import requests

    base = f"https://huggingface.co/datasets/{repo}/resolve/main"

    def read(name: str) -> bytes:
        r = requests.get(f"{base}/{name}", timeout=120)
        r.raise_for_status()
        return r.content

    return read, base


def main(argv: list[str] | None = None) -> int:
    import os

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--local", action="store_true", help="check data/open instead")
    parser.add_argument("--out", type=Path, default=Path("."), help="where to write the report")
    args = parser.parse_args(argv)
    if args.local:
        folder = get_settings().data_dir / "open"
        read, source = (lambda n: (folder / n).read_bytes()), str(folder)
    else:
        read, source = http_reader(os.environ.get("HF_OPEN_REPO", "").strip() or DEFAULT_REPO)
    try:
        checks = run_checks(read)
    except Exception as exc:  # the dataset itself can't be read: that is stale too
        log.error("Could not read the open dataset: %s", exc)
        checks = [
            Check("published", "Open dataset readable", None, None, None, False, str(exc)[:200])
        ]
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "freshness.md").write_text(report(checks, source), encoding="utf-8")
    (args.out / "freshness.json").write_text(json.dumps([asdict(c) for c in checks], indent=2))
    for c in checks:
        log.log(20 if c.ok else 40, "%-15s %s  age %s h  %s", c.name, "ok   " if c.ok else "STALE",
                c.age_hours, c.note)  # fmt: skip
    return 0 if all(c.ok for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
