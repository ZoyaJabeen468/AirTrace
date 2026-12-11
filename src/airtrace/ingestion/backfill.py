"""Historical backfill: download the past once (Chapter 1, Module 1 FE-4, objective BO-2).

Usage:
    .venv\\Scripts\\python -m airtrace.ingestion.backfill --dry-run          # show the plan only
    .venv\\Scripts\\python -m airtrace.ingestion.backfill --sources firms --limit 3
    python -m airtrace.ingestion.backfill --storage hf                      # on GitHub Actions

How it works:
1. **Plan:** split the period into **chunks** (a quarter for Open-Meteo, 5 days
   for FIRMS, 40 days per sensor for OpenAQ). Each chunk has a fixed file path.
2. **Skip what exists:** list the lake once and drop chunks already saved.
   That makes the backfill **resumable**: if it crashes or times out, run it
   again and it continues where it stopped.
3. **Fetch politely:** pause between requests to respect each API's limits.
4. **Upload in batches:** flush every N files, so a crash loses at most one batch.
5. **Manifest:** a JSON record of fetched / skipped / failed chunks.

Lake layout (separate from the live data, so the two are easy to tell apart):
    bronze/openmeteo_air_quality_history/year=2023/air_quality__2023-01-01_2023-03-31.json.gz
    bronze/openmeteo_weather_history/year=2023/weather__2023-01-01_2023-03-31.json.gz
    bronze/firms_history/instrument=VIIRS_NOAA20/VIIRS_NOAA20_SP__2023-11-01_2023-11-05.csv.gz
    bronze/openaq_history/sensor_id=123/hours__2023-01-01_2023-02-09.json.gz
    bronze/_backfills/backfill__<run_id>.json
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from airtrace.common.config import get_settings, load_cities
from airtrace.common.logging import get_logger
from airtrace.common.storage import Storage, get_storage
from airtrace.ingestion import firms as firms_mod
from airtrace.ingestion import open_meteo, openaq
from airtrace.ingestion.base import Context, RawFile, envelope
from airtrace.ingestion.http import make_session, redact

log = get_logger("backfill")

DEFAULT_START = date(2022, 8, 4)  # first day of CAMS global data on Open-Meteo


@dataclass
class Chunk:
    source: str
    path: str
    label: str
    fetch: Callable[[], RawFile]


# ---------- date helpers ----------


def quarters(start: date, end: date) -> list[tuple[date, date]]:
    """Split [start, end] at calendar-quarter boundaries (stable file names)."""
    out, cur = [], start
    while cur <= end:
        q_end_month = ((cur.month - 1) // 3 + 1) * 3
        next_q = date(cur.year + (q_end_month == 12), q_end_month % 12 + 1, 1)
        out.append((cur, min(next_q - timedelta(days=1), end)))
        cur = next_q
    return out


def windows(start: date, end: date, days: int) -> list[tuple[date, date]]:
    """Split [start, end] into consecutive windows of `days` days."""
    out, cur = [], start
    while cur <= end:
        out.append((cur, min(cur + timedelta(days=days - 1), end)))
        cur += timedelta(days=days)
    return out


# ---------- planners: one per source ----------


def plan_open_meteo(ctx: Context, start: date, end: date) -> list[Chunk]:
    chunks = []
    for a, b in quarters(start, end):
        for source, name, fn in (
            ("openmeteo_air_quality", "air_quality", open_meteo.fetch_air_quality_range),
            ("openmeteo_weather", "weather", open_meteo.fetch_weather_range),
        ):
            chunks.append(
                Chunk(
                    source=source,
                    path=f"bronze/{source}_history/year={a.year}/{name}__{a}_{b}.json.gz",
                    label=f"{name} {a}..{b}",
                    fetch=lambda fn=fn, a=a, b=b: fn(ctx, a.isoformat(), b.isoformat()),
                )
            )
    return chunks


FIRMS_INSTRUMENTS = ["VIIRS_NOAA20", "VIIRS_NOAA21", "VIIRS_SNPP", "MODIS"]
FIRMS_WINDOW_DAYS = 5  # the FIRMS area API serves at most 5 days per request


def firms_availability(ctx: Context) -> dict[str, tuple[date, date]]:
    key = ctx.settings.require("firms_map_key")
    url = f"https://firms.modaps.eosdis.nasa.gov/api/data_availability/csv/{key}/all"
    response = ctx.session.get(url, timeout=(10, 60))
    response.raise_for_status()
    rows = csv.DictReader(io.StringIO(response.text))
    return {
        r["data_id"]: (date.fromisoformat(r["min_date"]), date.fromisoformat(r["max_date"]))
        for r in rows
    }


def firms_ranges(
    avail: dict, instrument: str, start: date, end: date
) -> list[tuple[str, date, date]]:
    """Use the refined archive (SP) where it exists, and near-real-time (NRT) after it ends."""
    out = []
    sp, nrt = avail.get(f"{instrument}_SP"), avail.get(f"{instrument}_NRT")
    sp_end = None
    if sp:
        a, b = max(start, sp[0]), min(end, sp[1])
        if a <= b:
            out.append((f"{instrument}_SP", a, b))
        sp_end = sp[1]
    if nrt:
        a = max(start, nrt[0], (sp_end + timedelta(days=1)) if sp_end else nrt[0])
        b = min(end, nrt[1])
        if a <= b:
            out.append((f"{instrument}_NRT", a, b))
    return out


def plan_firms(ctx: Context, start: date, end: date) -> list[Chunk]:
    key = ctx.settings.require("firms_map_key")
    bbox = ",".join(str(v) for v in ctx.cities.firms_bbox)
    avail = firms_availability(ctx)

    def fetch(product: str, a: date, b: date) -> RawFile:
        days = (b - a).days + 1
        url = f"{firms_mod.AREA_URL.format(key=key, source=product, bbox=bbox, days=days)}/{a}"
        response = ctx.session.get(url, timeout=(10, 180))
        response.raise_for_status()
        if not response.text.startswith("latitude"):
            raise RuntimeError(f"unexpected FIRMS response: {response.text[:120]!r}")
        rows = max(len(response.text.strip().splitlines()) - 1, 0)
        return RawFile(name=product, ext="csv", data=response.content, records=rows)

    chunks = []
    for instrument in FIRMS_INSTRUMENTS:
        for product, ra, rb in firms_ranges(avail, instrument, start, end):
            for a, b in windows(ra, rb, FIRMS_WINDOW_DAYS):
                chunks.append(
                    Chunk(
                        source="firms",
                        path=f"bronze/firms_history/instrument={instrument}/{product}__{a}_{b}.csv.gz",
                        label=f"{product} {a}..{b}",
                        fetch=lambda p=product, a=a, b=b: fetch(p, a, b),
                    )
                )
    return chunks


OPENAQ_WINDOW_DAYS = 40  # 40 days x 24 h = 960 rows, under the API's 1000-row page limit


def plan_openaq(ctx: Context, start: date, end: date) -> list[Chunk]:
    locations = openaq._fetch_locations(ctx)
    chunks = []
    for loc in locations:
        first = (loc.get("datetimeFirst") or {}).get("utc")
        last = (loc.get("datetimeLast") or {}).get("utc")
        if not first or not last:
            continue
        a0 = max(start, date.fromisoformat(first[:10]))
        b0 = min(end, date.fromisoformat(last[:10]))
        if a0 > b0:
            continue
        for sensor in loc.get("sensors", []):
            if sensor.get("parameter", {}).get("name") != openaq.PM25:
                continue
            sid = sensor["id"]
            for a, b in windows(a0, b0, OPENAQ_WINDOW_DAYS):

                def fetch(sid=sid, loc_id=loc["id"], a=a, b=b) -> RawFile:
                    params = {
                        "datetime_from": f"{a}T00:00:00Z",
                        "datetime_to": f"{b + timedelta(days=1)}T00:00:00Z",
                        "limit": 1000,
                    }
                    body = openaq._get(
                        ctx, f"/sensors/{sid}/hours", params, None, openaq.SENSOR_TIMEOUT
                    )
                    request = {"path": f"/sensors/{sid}/hours", "location_id": loc_id, **params}
                    return RawFile(
                        name="hours",
                        ext="json",
                        data=envelope("openaq_history", ctx, request, body),
                        records=len(body.get("results", [])),
                    )

                chunks.append(
                    Chunk(
                        source="openaq",
                        path=f"bronze/openaq_history/sensor_id={sid}/hours__{a}_{b}.json.gz",
                        label=f"sensor {sid} {a}..{b}",
                        fetch=fetch,
                    )
                )
    return chunks


PLANNERS = {"open_meteo": plan_open_meteo, "firms": plan_firms, "openaq": plan_openaq}
PAUSE_S = {"openmeteo_air_quality": 10, "openmeteo_weather": 10, "firms": 0.5, "openaq": 1.2}


# ---------- runner ----------


def run_backfill(
    chunks: list[Chunk],
    storage: Storage,
    ctx: Context,
    flush_every: int = 25,
    pause: dict[str, float] | None = None,
    time_budget_s: float = 5.5 * 3600,  # stop before GitHub's 6-hour job limit
) -> dict:
    pause = PAUSE_S if pause is None else pause
    secrets = [ctx.settings.firms_map_key, ctx.settings.openaq_api_key, ctx.settings.hf_token]
    run_id = ctx.now.strftime("%Y%m%dT%H%M%SZ")

    existing: set[str] = set()
    for prefix in sorted({c.path.split("/")[1] for c in chunks}):
        existing |= storage.list(f"bronze/{prefix}")
    todo = [c for c in chunks if c.path not in existing]
    log.info(
        "Plan: %d chunks, %d already in lake, %d to fetch",
        len(chunks),
        len(chunks) - len(todo),
        len(todo),
    )

    stats = {
        "planned": len(chunks),
        "skipped_existing": len(chunks) - len(todo),
        "fetched": 0,
        "failed": 0,
        "records": 0,
    }
    failures, unflushed = [], 0
    deadline = time.monotonic() + time_budget_s
    for i, chunk in enumerate(todo, 1):
        if time.monotonic() > deadline:
            log.warning("Time budget reached after %d chunks; re-run to continue", i - 1)
            stats["stopped_early"] = True
            break
        try:
            raw = chunk.fetch()
            storage.write(chunk.path, gzip.compress(raw.data, mtime=0))
            stats["fetched"] += 1
            stats["records"] += raw.records
            unflushed += 1
        except Exception as exc:
            stats["failed"] += 1
            failures.append(
                {
                    "chunk": chunk.label,
                    "error": redact(f"{type(exc).__name__}: {exc}", secrets)[:300],
                }
            )
        if unflushed >= flush_every:
            storage.flush(f"backfill {run_id}: batch up to chunk {i}/{len(todo)}")
            unflushed = 0
        if i % 50 == 0 or i == len(todo):
            log.info(
                "  ... %d/%d chunks (%d failed, %d records)",
                i,
                len(todo),
                stats["failed"],
                stats["records"],
            )
        time.sleep(pause.get(chunk.source, 0))

    manifest = {
        "run_id": run_id,
        "sources": sorted({c.source for c in chunks}),
        "started_at": ctx.now.isoformat(),
        "finished_at": datetime.now(UTC).isoformat(),
        "storage": storage.describe(),
        **stats,
        "failures": failures[:200],
    }
    storage.write(
        f"bronze/_backfills/backfill__{run_id}.json", json.dumps(manifest, indent=2).encode()
    )
    storage.flush(f"backfill {run_id}: done ({stats['fetched']} fetched, {stats['failed']} failed)")
    return manifest


def main(argv: list[str] | None = None) -> int:
    yesterday = datetime.now(UTC).date() - timedelta(days=1)
    parser = argparse.ArgumentParser(description="Backfill historical data into Bronze.")
    parser.add_argument("--sources", nargs="+", choices=sorted(PLANNERS), default=sorted(PLANNERS))
    parser.add_argument("--start", type=date.fromisoformat, default=DEFAULT_START)
    parser.add_argument("--end", type=date.fromisoformat, default=yesterday)
    parser.add_argument("--storage", choices=["local", "hf"])
    parser.add_argument("--limit", type=int, help="fetch at most N chunks (for testing)")
    parser.add_argument("--dry-run", action="store_true", help="print the plan and exit")
    args = parser.parse_args(argv)

    settings = get_settings()
    ctx = Context(settings, load_cities(), make_session(), datetime.now(UTC).replace(microsecond=0))
    chunks = [c for s in args.sources for c in PLANNERS[s](ctx, args.start, args.end)]

    if args.dry_run:
        by_source: dict[str, int] = {}
        for c in chunks:
            by_source[c.source] = by_source.get(c.source, 0) + 1
        for source, n in by_source.items():
            log.info("%-22s %5d chunks", source, n)
        for c in chunks[:3] + chunks[-2:]:
            log.info("  e.g. %s", c.path)
        return 0

    storage = get_storage(settings, args.storage)
    if args.limit:
        existing = set().union(
            *(storage.list(f"bronze/{p}") for p in {c.path.split("/")[1] for c in chunks})
        )
        chunks = [c for c in chunks if c.path not in existing][: args.limit]
    manifest = run_backfill(chunks, storage, ctx)
    log.info(
        "Backfill %s: %s",
        manifest["run_id"],
        {k: manifest[k] for k in ("fetched", "skipped_existing", "failed", "records")},
    )
    return 0 if manifest["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
