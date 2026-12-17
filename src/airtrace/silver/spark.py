"""Spark session and Parquet writing, set up the same way everywhere.

Spark runs in **local mode** (`local[*]`): the driver and executors are
threads in one process, using every CPU core. The same code would run on a
cluster by only changing `master`.

Windows note: Spark can *read* files on Windows but needs Hadoop's
`winutils.exe` to *write* them. Installing that means a system-level change,
so on Windows (development only) `write_parquet` hands the finished DataFrame
to Apache Arrow, which writes identical Parquet files. On Linux (GitHub
Actions, Codespaces) Spark writes natively.
"""

from __future__ import annotations

import glob
import os
import shutil
import sys
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession

ON_WINDOWS = os.name == "nt"


def _find_windows_jdk() -> str | None:
    """Spark 4 supports Java 17/21. Prefer an installed JDK 21/17 for this process only."""
    for pattern in (
        r"C:\Program Files\Microsoft\jdk-21*",
        r"C:\Program Files\Microsoft\jdk-17*",
        r"C:\Program Files\Java\jdk-21*",
        r"C:\Program Files\Java\jdk-17*",
        r"C:\Program Files\Eclipse Adoptium\jdk-21*",
        r"C:\Program Files\Eclipse Adoptium\jdk-17*",
    ):
        matches = sorted(glob.glob(pattern))
        if matches:
            return matches[-1]
    return None


def get_spark(app: str = "airtrace-silver", cores: str = "*", memory: str = "4g") -> SparkSession:
    if ON_WINDOWS and not os.environ.get("JAVA_HOME"):
        jdk = _find_windows_jdk()
        if jdk:
            os.environ["JAVA_HOME"] = jdk  # this Python process only; Windows is untouched
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)

    return (
        SparkSession.builder.master(f"local[{cores}]")
        .appName(app)
        .config("spark.driver.memory", memory)
        .config("spark.sql.session.timeZone", "UTC")  # all timestamps are UTC
        .config("spark.sql.shuffle.partitions", "8")  # small data: avoid 200 tiny tasks
        .config("spark.ui.enabled", "false")
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.driver.maxResultSize", "2g")
        # Standard Parquet timestamps (not the legacy INT96) that BigQuery and DuckDB read
        .config("spark.sql.parquet.outputTimestampType", "TIMESTAMP_MICROS")
        .config("spark.sql.parquet.compression.codec", "zstd")
        .getOrCreate()
    )


def write_parquet(
    df: DataFrame,
    path: Path | str,
    partition_by: list[str] | None = None,
    sort_by: list[str] | None = None,
) -> int:
    """Write `df` as a Parquet dataset (replacing it). Returns the row count.

    The output is **deterministic** (Fix 5): one file per partition, rows sorted by
    `sort_by`, stable file names. The same rows always give byte-identical files, so when
    Silver is pushed to the lake, partitions that did not change (e.g. past years) are
    recognised by their hash and cost no new storage or upload.
    """
    path = Path(path)
    if path.exists():
        shutil.rmtree(path)

    if not ON_WINDOWS or os.environ.get("HADOOP_HOME"):
        out = df.repartition(*partition_by) if partition_by else df.coalesce(1)
        out = out.sortWithinPartitions(*(partition_by or []), *(sort_by or []))
        writer = out.write.mode("overwrite")
        if partition_by:
            writer = writer.partitionBy(*partition_by)
        writer.parquet(str(path))
        stable_names(path)
        return df.count()

    import pyarrow.dataset as ds

    if sort_by:
        df = df.sortWithinPartitions(*sort_by)

    # toArrow() copies data into this Python process (the "driver"), so a big
    # table is written one partition value at a time to keep memory bounded.
    options = ds.ParquetFileFormat().make_write_options(compression="zstd")
    if partition_by:
        values = [tuple(r) for r in df.select(*partition_by).distinct().collect()]
        chunks = []
        for v in values:
            cond = None
            for c, x in zip(partition_by, v, strict=True):
                term = df[c] == x if x is not None else df[c].isNull()
                cond = term if cond is None else cond & term
            chunks.append(df.where(cond))
    else:
        chunks = [df]

    rows = 0
    for i, chunk in enumerate(chunks):
        table = chunk.toArrow()
        rows += table.num_rows
        ds.write_dataset(
            table,
            base_dir=str(path),
            format="parquet",
            partitioning=partition_by or None,
            partitioning_flavor="hive" if partition_by else None,  # folder names like year=2024
            basename_template=f"part-{i:05d}-{{i}}.parquet",
            existing_data_behavior="overwrite_or_ignore",
            file_options=options,
        )
    return rows


def stable_names(path: Path) -> None:
    """Rename Spark's part-00003-<random id>.c000.zstd.parquet files to part-00000.parquet,
    part-00001.parquet ... in each folder, and make their bytes reproducible, so a
    partition whose rows did not change is byte-identical to the last build."""
    folders = {f.parent for f in path.rglob("part-*.parquet")}
    for folder in folders:
        for i, f in enumerate(sorted(folder.glob("part-*.parquet"))):
            target = folder / f"part-{i:05d}.parquet"
            f.rename(target)
            canonical_parquet(target)
    for junk in [*path.rglob("*.crc"), *path.rglob("_SUCCESS")]:
        junk.unlink()


def canonical_parquet(file: Path) -> None:
    """Rewrite one Parquet file with pyarrow. Spark's writer (parquet-mr) lists each
    column's encodings from a hash set, in an order that changes from run to run, so the
    same rows gave different bytes and the Hub stored a new copy every build (measured in
    Fix 5). pyarrow writes the same bytes for the same table."""
    import pyarrow.parquet as pq

    table = pq.read_table(file)
    tmp = file.with_suffix(".tmp")
    pq.write_table(table, tmp, compression="zstd", write_statistics=True)
    tmp.replace(file)
