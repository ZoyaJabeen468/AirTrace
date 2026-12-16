"""Build the Silver layer from Bronze (Chapter 1, Module 3 FE-4).

    .venv\\Scripts\\python -m airtrace.silver.build          # reads data/bronze, writes data/silver

Silver tables (Parquet, zstd-compressed, Hive-partitioned):

| table                   | one row per                      | partitioned by |
|-------------------------|----------------------------------|----------------|
| cities                  | city                             | –              |
| air_quality_hourly      | city × hour  (complete grid)     | year           |
| air_quality_forecasts   | city × issue time × valid hour   | issue_month    |
| weather_hourly          | city × hour  (complete grid)     | year           |
| fires                   | satellite fire detection         | acq_month      |
| fire_city               | fire × city within 300 km        | acq_month      |
| openaq_hourly           | sensor × hour                    | year           |
| openaq_sensors          | PM2.5 sensor (+ nearest city)    | –              |

The build is a **full rebuild**: Silver is recomputed from all of Bronze every
time. At our size (a few million rows) that takes minutes, and it means Silver
can never drift from Bronze. Fixing a bug is just "re-run the build".

Fix 5 measured where the cost grows: not the compute (steady ~2.5-3.5 min) but
storage and transfer. So the output is deterministic (see `write_parquet`): a
partition whose rows did not change is byte-identical, and the lake keeps only
what changed. Bronze is cached between runs, so only new Bronze is downloaded.
"""

from __future__ import annotations

import glob
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from airtrace.common.config import get_settings, load_cities
from airtrace.common.logging import get_logger
from airtrace.silver import transforms as T
from airtrace.silver.spark import get_spark, write_parquet

log = get_logger("silver")

AQ_VARS = [
    "pm2_5",
    "pm10",
    "nitrogen_dioxide",
    "ozone",
    "sulphur_dioxide",
    "carbon_monoxide",
    "aerosol_optical_depth",
    "dust",
    "us_aqi",
]
WEATHER_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "surface_pressure",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "boundary_layer_height",
]


def files(bronze: Path, *patterns: str) -> list[str]:
    out: list[str] = []
    for p in patterns:
        out += [Path(f).resolve().as_posix() for f in glob.glob(str(bronze / p), recursive=True)]
    return sorted(out)


def read_json(spark: SparkSession, paths: list[str]) -> DataFrame | None:
    return spark.read.json(paths) if paths else None


def read_csv(spark: SparkSession, paths: list[str]) -> DataFrame | None:
    if not paths:
        return None
    df = spark.read.option("header", True).option("recursiveFileLookup", "true").csv(paths)
    return df.select("*", F.col("_metadata.file_path").alias("file_path"))


def cities_df(spark: SparkSession) -> DataFrame:
    rows = [(c.code, c.name, c.name_ur, c.province, c.lat, c.lon) for c in load_cities().cities]
    return spark.createDataFrame(
        rows,
        "city_code string, city_name string, city_name_ur string, province string, "
        "city_lat double, city_lon double",
    )


def union_all(dfs: list[DataFrame | None]) -> DataFrame | None:
    dfs = [d for d in dfs if d is not None]
    if not dfs:
        return None
    out = dfs[0]
    for d in dfs[1:]:
        out = out.unionByName(d, allowMissingColumns=True)
    return out


# ---------------------------------------------------------------- table builders


def build_air_quality(spark, bronze):
    live = read_json(spark, files(bronze, "openmeteo_air_quality/**/*.json.gz"))
    hist = read_json(spark, files(bronze, "openmeteo_air_quality_history/**/*.json.gz"))
    rows = union_all(
        [
            T.parse_open_meteo(hist, "cams_history") if hist is not None else None,
            T.parse_open_meteo(live, "cams_live") if live is not None else None,
        ]
    )
    analysis, forecasts = T.split_analysis_forecast(rows)
    # Same city-hour fetched many times: the most recent fetch is the most refined.
    analysis = T.deduplicate(analysis, ["city_code", "ts_utc"], [F.col("fetched_at").desc()])
    hourly = T.complete_hourly(analysis, "city_code", AQ_VARS).withColumn("year", F.year("ts_utc"))
    forecasts = forecasts.withColumn("issue_month", F.date_format("issued_at", "yyyy-MM"))
    return hourly, forecasts


def build_weather(spark, bronze):
    live = read_json(spark, files(bronze, "openmeteo_weather/**/*.json.gz"))
    hist = read_json(spark, files(bronze, "openmeteo_weather_history/**/*.json.gz"))
    rows = union_all(
        [
            T.parse_open_meteo(hist, "era5") if hist is not None else None,
            T.parse_open_meteo(live, "forecast_model") if live is not None else None,
        ]
    )
    analysis, _ = T.split_analysis_forecast(rows)  # weather forecasts stay in Bronze for now
    # Prefer ERA5 reanalysis (the scientific reference) over the forecast model.
    era5_first = F.when(F.col("product") == "era5", 0).otherwise(1)
    analysis = T.deduplicate(
        analysis, ["city_code", "ts_utc"], [era5_first, F.col("fetched_at").desc()]
    )
    return T.complete_hourly(analysis, "city_code", WEATHER_VARS).withColumn(
        "year", F.year("ts_utc")
    )


def build_fires(spark, bronze, cities):
    viirs = read_csv(
        spark, files(bronze, "firms_history/instrument=VIIRS_*/*.csv.gz", "firms/**/VIIRS_*.csv.gz")
    )
    modis = read_csv(
        spark, files(bronze, "firms_history/instrument=MODIS/*.csv.gz", "firms/**/MODIS_*.csv.gz")
    )
    fires = union_all(
        [
            T.parse_firms(viirs, "viirs") if viirs is not None else None,
            T.parse_firms(modis, "modis") if modis is not None else None,
        ]
    )
    fires = T.dedup_fires(fires)
    return fires, T.fires_near_cities(fires, cities)


def build_openaq(spark, bronze, cities):
    live = read_json(spark, files(bronze, "openaq/**/sensor_hours__*.json.gz"))
    hist = read_json(spark, files(bronze, "openaq_history/**/*.json.gz"))
    locs = read_json(spark, files(bronze, "openaq/**/locations__*.json.gz"))
    hours = union_all(
        [
            T.parse_openaq_history(hist) if hist is not None else None,
            T.parse_openaq_live(live) if live is not None else None,
        ]
    )
    sensors = T.parse_openaq_sensors(locs, cities) if locs is not None else None
    return T.clean_openaq(hours), sensors


# ---------------------------------------------------------------- checks + main


def profile(df: DataFrame, keys: list[str], time_col: str | None) -> dict:
    """Row count, key uniqueness and time range: a quick health check per table."""
    stats = {"rows": df.count()}
    stats["duplicate_keys"] = df.groupBy(*keys).count().where("count > 1").count()
    if time_col:
        r = df.agg(F.min(time_col).alias("a"), F.max(time_col).alias("b")).first()
        stats["from"], stats["to"] = str(r["a"]), str(r["b"])
    return stats


TABLES = {
    # name: (keys, time column, partition columns)
    "cities": (["city_code"], None, None),
    "air_quality_hourly": (["city_code", "ts_utc"], "ts_utc", ["year"]),
    "air_quality_forecasts": (["city_code", "issued_at", "valid_ts"], "valid_ts", ["issue_month"]),
    "weather_hourly": (["city_code", "ts_utc"], "ts_utc", ["year"]),
    "fires": (["fire_id"], "acq_ts_utc", ["acq_month"]),
    "fire_city": (["fire_id", "city_code"], "acq_ts_utc", ["acq_month"]),
    "openaq_hourly": (["sensor_id", "ts_utc"], "ts_utc", ["year"]),
    "openaq_sensors": (["sensor_id"], None, None),
}


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    bronze, silver = settings.data_dir / "bronze", settings.data_dir / "silver"
    if not bronze.exists():
        log.error(
            "No Bronze data at %s. Run: python -m airtrace.common.lake_sync pull bronze", bronze
        )
        return 1

    started = time.monotonic()
    spark = get_spark()
    spark.sparkContext.setLogLevel("ERROR")
    cities = cities_df(spark)

    aq_hourly, aq_fc = build_air_quality(spark, bronze)
    fires, fire_city = build_fires(spark, bronze, cities)
    oaq_hourly, oaq_sensors = build_openaq(spark, bronze, cities)
    outputs = {
        "cities": cities,
        "air_quality_hourly": aq_hourly,
        "air_quality_forecasts": aq_fc,
        "weather_hourly": build_weather(spark, bronze),
        "fires": fires,
        "fire_city": fire_city,
        "openaq_hourly": oaq_hourly,
        "openaq_sensors": oaq_sensors,
    }

    manifest = {"built_at": datetime.now(UTC).isoformat(), "tables": {}}
    for name, df in outputs.items():
        if df is None:
            log.warning("%-22s skipped (no Bronze input)", name)
            continue
        keys, tcol, parts = TABLES[name]
        t0 = time.monotonic()
        df = df.cache()  # computed once, then reused for the checks and the write
        stats = profile(df, keys, tcol)
        write_parquet(df, silver / name, parts, sort_by=keys)
        df.unpersist()
        stats["seconds"] = round(time.monotonic() - t0, 1)
        manifest["tables"][name] = stats
        flag = (
            "" if stats["duplicate_keys"] == 0 else f"  !! {stats['duplicate_keys']} duplicate keys"
        )
        log.info(
            "%-22s %10s rows  %s → %s  (%.0fs)%s",
            name,
            f"{stats['rows']:,}",
            stats.get("from", "")[:10],
            stats.get("to", "")[:10],
            stats["seconds"],
            flag,
        )

    manifest["seconds"] = round(time.monotonic() - started, 1)
    (silver / "_build.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    spark.stop()
    bad = [n for n, s in manifest["tables"].items() if s["duplicate_keys"]]
    log.info(
        "Silver build finished in %.0fs%s",
        manifest["seconds"],
        f"; duplicates in {bad}" if bad else "",
    )
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
