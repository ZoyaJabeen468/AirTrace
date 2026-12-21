"""Load the Silver Parquet tables into BigQuery (Chapter 1, Module 4 FE-1).

    python -m airtrace.warehouse.load_bq                 # all tables
    python -m airtrace.warehouse.load_bq --tables cities fires

Each table becomes `<project>.airtrace_silver.<table>` and is fully replaced
(WRITE_TRUNCATE), the same "full rebuild" idea as Silver itself.

Why load jobs? In BigQuery, **load jobs are free**; only queries and storage
count against the sandbox limits (1 TB of queries and 10 GB of storage a month).
Streaming inserts and DML (INSERT/MERGE) are not allowed in the sandbox at all,
so a load job is the right tool here.

Each table's Parquet files are first combined into one file, batch by batch
(so memory stays small), and then uploaded in a single load job.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

from airtrace.common.config import get_settings
from airtrace.common.logging import get_logger

log = get_logger("load_bq")

TABLES = [
    "cities",
    "air_quality_hourly",
    "air_quality_forecasts",
    "weather_hourly",
    "fires",
    "fire_city",
    "openaq_hourly",
    "openaq_sensors",
]
# Module 7: the forecasts made in Python, scored by dbt next to everything else
EXTRA_TABLES = {
    "forecast_backtest": "forecast/backtest",
    "forecast_issued": "forecast/issued",
}
DATASET = "airtrace_silver"
LOCATION = "US"  # BigQuery sandbox default; dbt's prod target uses the same


def combine_parquet(table_dir: Path, out_file: Path, unify: bool = False) -> int:
    """Stream every Parquet file under `table_dir` into one file. Returns the row count.

    Hive partition folders (year=2024/) are not turned into columns: every value
    they hold is already a real column (e.g. ts_utc), so nothing is lost.
    """
    dataset = ds.dataset(table_dir, format="parquet")  # skips _SUCCESS and .crc files
    # Files written at different times can have different columns (P0.3 added forecast
    # provenance columns to new issued forecasts only). Use every file's columns, so a
    # column is never dropped because the first file is old; older files get NULLs there.
    # Only for tables asked to (the forecast files); Spark tables keep their single schema.
    schemas = [f.physical_schema for f in dataset.get_fragments()] if unify else []
    if schemas:
        unified = pa.unify_schemas(schemas, promote_options="permissive")
        dataset = ds.dataset(table_dir, format="parquet", schema=unified)
    rows = 0
    # BigQuery reads microsecond timestamps as TIMESTAMP, but nanosecond ones as plain
    # INT64 numbers, so times are always written in microseconds.
    with pq.ParquetWriter(
        out_file,
        dataset.schema,
        compression="zstd",
        coerce_timestamps="us",
        allow_truncated_timestamps=True,
    ) as writer:
        for batch in dataset.to_batches(batch_size=200_000):
            writer.write_batch(batch)
            rows += batch.num_rows
    return rows


def make_client(settings):
    from google.cloud import bigquery
    from google.oauth2 import service_account

    keyfile = settings.require("gcp_sa_keyfile")
    creds = service_account.Credentials.from_service_account_file(keyfile)
    return bigquery.Client(project=settings.require("gcp_project_id"), credentials=creds)


def load_table(client, base: Path, name: str, workdir: Path, folder: Path | None = None) -> int:
    from google.cloud import bigquery

    local = workdir / f"{name}.parquet"
    rows = combine_parquet(folder or base / name, local, unify=name in EXTRA_TABLES)
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    table_id = f"{client.project}.{DATASET}.{name}"
    with local.open("rb") as f:
        job = client.load_table_from_file(f, table_id, job_config=job_config)
    job.result()  # wait; raises if the load failed
    local.unlink()
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    every = TABLES + list(EXTRA_TABLES)
    parser.add_argument("--tables", nargs="+", default=every, choices=every)
    args = parser.parse_args(argv)

    settings = get_settings()
    silver = settings.data_dir / "silver"
    folders = {t: silver / t for t in TABLES}
    folders.update({t: settings.data_dir / sub for t, sub in EXTRA_TABLES.items()})
    missing = [t for t in args.tables if not folders[t].exists()]
    if missing:
        log.error("Silver tables not found: %s. Build Silver first.", ", ".join(missing))
        return 1

    from google.cloud import bigquery

    client = make_client(settings)
    dataset = bigquery.Dataset(f"{client.project}.{DATASET}")
    dataset.location = LOCATION
    client.create_dataset(dataset, exists_ok=True)

    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        for name in args.tables:
            t0 = time.monotonic()
            try:
                rows = load_table(client, silver, name, Path(tmp), folders[name])
                log.info("%-22s %10s rows loaded (%.0fs)", name, f"{rows:,}", time.monotonic() - t0)
            except Exception as exc:  # keep loading the other tables
                failed.append(name)
                log.error("%-22s FAILED: %s", name, exc)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
