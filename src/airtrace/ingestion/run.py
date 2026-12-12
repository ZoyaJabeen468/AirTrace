"""Run the collectors and write their raw output to the Bronze layer.

Usage:
    .venv\\Scripts\\python -m airtrace.ingestion.run                 # all sources
    .venv\\Scripts\\python -m airtrace.ingestion.run --sources firms
    .venv\\Scripts\\python -m airtrace.ingestion.run --storage hf    # write to the cloud lake

Bronze layout (Hive-style partitions: `key=value` folder names):

    bronze/<source>/ingest_date=YYYY-MM-DD/<name>__<run_id>.<ext>.gz
    bronze/_runs/ingest_date=YYYY-MM-DD/run__<run_id>.json       # run manifest

Partitioning is by **ingestion date** (when we collected the data), not by the
dates *inside* the data. One response covers past and future hours, so the
fetch date is the only stable key. Silver later reorganises by event time.

Design choices:
* **Append-only, never overwrite**: every run gets a unique `run_id`, so Bronze
  is a full history of everything ever received. Overlapping fetches
  (each run re-fetches about 3 days) are deduplicated later, in Silver.
* **Partial success**: if OpenAQ is down, Open-Meteo and FIRMS are still saved.
  The run then exits with code 1, so the scheduler marks it failed and alerts.
* **Run manifest**: a small JSON log per run (what, how many rows, how long,
  which errors). It's the evidence for objective BO-1 (≥95% successful runs).
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime

from airtrace.common.config import get_settings, load_cities
from airtrace.common.logging import get_logger
from airtrace.common.storage import Storage, get_storage
from airtrace.ingestion.base import Context, RawFile
from airtrace.ingestion.firms import collect_fires
from airtrace.ingestion.http import make_session, redact
from airtrace.ingestion.open_meteo import collect_air_quality, collect_weather
from airtrace.ingestion.openaq import collect_openaq

log = get_logger("ingest")

COLLECTORS: dict[str, Callable[[Context], list[RawFile]]] = {
    "openmeteo_air_quality": collect_air_quality,
    "openmeteo_weather": collect_weather,
    "firms": collect_fires,
    "openaq": collect_openaq,
}


def bronze_path(source: str, ingest_date: str, name: str, run_id: str, ext: str) -> str:
    return f"bronze/{source}/ingest_date={ingest_date}/{name}__{run_id}.{ext}.gz"


def run(
    sources: list[str],
    storage: Storage,
    ctx: Context,
    collectors: dict[str, Callable[[Context], list[RawFile]]] = COLLECTORS,
) -> dict:
    run_id = ctx.now.strftime("%Y%m%dT%H%M%SZ")
    ingest_date = ctx.now.strftime("%Y-%m-%d")
    secrets = [ctx.settings.firms_map_key, ctx.settings.openaq_api_key, ctx.settings.hf_token]

    manifest = {
        "run_id": run_id,
        "started_at": ctx.now.isoformat(),
        "storage": storage.describe(),
        "trigger": os.getenv("GITHUB_EVENT_NAME", "manual"),
        "git_sha": os.getenv("GITHUB_SHA"),
        "sources": [],
    }

    for source in sources:
        started = time.monotonic()
        entry = {"source": source, "status": "ok", "files": []}
        try:
            for raw in collectors[source](ctx):
                path = bronze_path(source, ingest_date, raw.name, run_id, raw.ext)
                payload = gzip.compress(raw.data, mtime=0)  # lossless; ~10x smaller
                storage.write(path, payload)
                entry["files"].append(
                    {"path": path, "records": raw.records, "bytes": len(payload), **raw.meta}
                )
            log.info(
                "%-22s ok   %6d records in %d file(s)",
                source,
                sum(f["records"] for f in entry["files"]),
                len(entry["files"]),
            )
        except Exception as exc:
            entry["status"] = "failed"
            entry["error"] = redact(f"{type(exc).__name__}: {exc}", secrets)[:500]
            log.error("%-22s FAILED %s", source, entry["error"])
        entry["duration_s"] = round(time.monotonic() - started, 1)
        manifest["sources"].append(entry)

    manifest["finished_at"] = datetime.now(UTC).isoformat()
    manifest["status"] = (
        "ok" if all(s["status"] == "ok" for s in manifest["sources"]) else "partial_failure"
    )
    storage.write(
        f"bronze/_runs/ingest_date={ingest_date}/run__{run_id}.json",
        json.dumps(manifest, indent=2).encode("utf-8"),
    )
    storage.flush(f"bronze: ingestion run {run_id} ({manifest['status']})")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect raw data into the Bronze layer.")
    parser.add_argument(
        "--sources", nargs="+", choices=sorted(COLLECTORS), default=list(COLLECTORS)
    )
    parser.add_argument("--storage", choices=["local", "hf"], help="override STORAGE_BACKEND")
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="exit 0 if at least one source worked (the pipeline goes on with what it has)",
    )
    args = parser.parse_args(argv)

    settings = get_settings()
    storage = get_storage(settings, args.storage)
    ctx = Context(
        settings=settings,
        cities=load_cities(),
        session=make_session(),
        now=datetime.now(UTC).replace(microsecond=0),
    )
    log.info("Run started: %d source(s) -> %s", len(args.sources), storage.describe())
    manifest = run(args.sources, storage, ctx)
    log.info("Run %s finished: %s", manifest["run_id"], manifest["status"])
    return exit_code(manifest, args.allow_partial)


def exit_code(manifest: dict, allow_partial: bool = False) -> int:
    """0 = all sources ok; 1 = failure. With allow_partial, only "every source failed"
    is a failure: one API being down shouldn't stop Silver/Gold from refreshing."""
    failed = [s["source"] for s in manifest["sources"] if s["status"] != "ok"]
    if not failed:
        return 0
    if allow_partial and len(failed) < len(manifest["sources"]):
        msg = f"Sources failed this run: {', '.join(failed)} (continuing with the others)"
        log.warning(msg)
        if os.getenv("GITHUB_ACTIONS"):
            print(f"::warning::{msg}")  # shows as a yellow note on the GitHub run
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
