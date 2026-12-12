"""Spark Structured Streaming: rolling averages and alert events (Module 2 FE-2, FE-3).

    python -m airtrace.streaming.stream_job --run-seconds 900

Reads every airtrace.readings.* topic and, per city, computes
  * a rolling 15-minute average, updated every minute (sliding window 15 min / 1 min)
  * a rolling 1-hour average, updated every 5 minutes (sliding window 60 min / 5 min)
on EVENT time (when the reading was measured, not when it arrived). A watermark tells
Spark how long to wait for late readings before a window's state can be dropped.

Every micro-batch (every 5 seconds):
  * the updated windows go to the topic airtrace.rolling (and to Parquet for the report)
  * the "trailing" 15-minute window of each city (the one that ends just after its newest
    reading) is checked against the alert rules; new alerts go to airtrace.alerts.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from airtrace.common.config import get_settings
from airtrace.common.logging import get_logger
from airtrace.streaming.alerts import AlertState, level_of
from airtrace.streaming.kafka_io import BOOTSTRAP, READINGS_PATTERN, TOPIC_ALERTS, TOPIC_ROLLING

log = get_logger("stream.job")

WINDOWS = {15: "1 minute", 60: "5 minutes"}  # length in minutes -> slide


def reading_schema():
    from pyspark.sql import types as T

    return T.StructType(
        [
            T.StructField("event_id", T.StringType()),
            T.StructField("source", T.StringType()),
            T.StructField("provider", T.StringType()),
            T.StructField("sensor_id", T.StringType()),
            T.StructField("city_code", T.StringType()),
            T.StructField("pm25", T.DoubleType()),
            T.StructField("event_ts", T.StringType()),
            T.StructField("produced_at", T.StringType()),
        ]
    )


def parse_readings(raw):
    """Kafka rows (binary value) -> typed readings. Works on streaming and batch frames."""
    from pyspark.sql import functions as F

    r = F.from_json(F.col("value").cast("string"), reading_schema()).alias("r")
    return (
        raw.select(r, F.col("timestamp").alias("kafka_ts"))
        .select("r.*", "kafka_ts")
        .withColumn("event_ts", F.to_timestamp("event_ts"))
        .withColumn("produced_at", F.to_timestamp("produced_at"))
        .where(F.col("pm25").isNotNull() & (F.col("pm25") >= 0) & F.col("event_ts").isNotNull())
    )


def rolling(readings, minutes: int):
    """Sliding-window average per city. Works on streaming and batch frames."""
    from pyspark.sql import functions as F

    return (
        readings.groupBy(
            F.window("event_ts", f"{minutes} minutes", WINDOWS[minutes]), F.col("city_code")
        )
        .agg(
            F.avg("pm25").alias("pm25_avg"),
            F.count("*").alias("readings"),
            F.approx_count_distinct("sensor_id").alias("sensors"),
            F.max("event_ts").alias("last_event_ts"),
            F.max("produced_at").alias("last_produced_at"),
        )
        .select(
            "city_code",
            F.lit(minutes).alias("window_minutes"),
            F.col("window.start").alias("window_start"),
            F.col("window.end").alias("window_end"),
            "pm25_avg",
            "readings",
            "sensors",
            "last_event_ts",
            "last_produced_at",
        )
    )


def trailing_windows(rows: list[dict], slide_minutes: int = 1) -> dict[str, dict]:
    """Per city, the window that ends within one slide after the city's newest reading,
    i.e. the window covering the last 15 minutes. Later windows only hold the newest data."""
    newest: dict[str, datetime] = {}
    for r in rows:
        c = r["city_code"]
        newest[c] = max(newest.get(c, r["last_event_ts"]), r["last_event_ts"])
    out = {}
    for r in rows:
        t = newest[r["city_code"]]
        gap = (r["window_end"] - t).total_seconds()
        if 0 < gap <= slide_minutes * 60:
            out[r["city_code"]] = r
    return out


class AlertSink:
    """foreachBatch handler: save the rolling rows, decide alerts, publish both to Kafka."""

    def __init__(self, out_dir: Path, state_file: Path, alerts: bool = True):
        self.out_dir = out_dir
        self.alerts = alerts
        self.state_file = state_file
        self.state = (
            AlertState.from_dict(json.loads(state_file.read_text(encoding="utf-8")))
            if state_file.exists()
            else AlertState()
        )

    def __call__(self, batch, batch_id: int) -> None:
        from pyspark.sql import functions as F

        if batch.isEmpty():
            return
        batch = batch.persist()
        # 1. every updated window -> topic airtrace.rolling and Parquet
        (
            batch.select(F.col("city_code").alias("key"), F.to_json(F.struct("*")).alias("value"))
            .write.format("kafka")
            .option("kafka.bootstrap.servers", BOOTSTRAP)
            .option("topic", TOPIC_ROLLING)
            .save()
        )
        batch.withColumn("batch_id", F.lit(batch_id)).write.mode("append").parquet(
            str(self.out_dir / "rolling")
        )
        if not self.alerts:
            batch.unpersist()
            return
        # 2. alerts from each city's trailing 15-minute window
        rows = [r.asDict() for r in batch.where("window_minutes = 15").collect()]
        now = datetime.now(UTC)
        alerts = []
        for city, r in trailing_windows(rows).items():
            kind = self.state.decide(city, r["pm25_avg"], now)
            if kind:
                alerts.append(
                    {
                        "alert_id": f"{city}-{now:%Y%m%dT%H%M%S}",
                        "kind": kind,
                        "city_code": city,
                        "level": level_of(r["pm25_avg"]),
                        "pm25_15min": round(r["pm25_avg"], 1),
                        "sensors": r["sensors"],
                        "window_start": r["window_start"].isoformat(),
                        "window_end": r["window_end"].isoformat(),
                        # newest reading behind this alert: the start of the latency clock
                        "trigger_produced_at": r["last_produced_at"]
                        .replace(tzinfo=UTC)
                        .isoformat(),
                        "alert_created_at": now.isoformat(timespec="milliseconds"),
                    }
                )
        batch.unpersist()
        if alerts:
            spark = batch.sparkSession
            df = spark.createDataFrame(
                [(a["city_code"], json.dumps(a)) for a in alerts], "key string, value string"
            )
            df.write.format("kafka").option("kafka.bootstrap.servers", BOOTSTRAP).option(
                "topic", TOPIC_ALERTS
            ).save()
            self.state_file.write_text(json.dumps(self.state.to_dict()), encoding="utf-8")
            for a in alerts:
                log.info(
                    "ALERT %s %s level %d (PM2.5 %.0f)",
                    a["kind"],
                    a["city_code"],
                    a["level"],
                    a["pm25_15min"],
                )


def kafka_package() -> str:
    import pyspark

    return f"org.apache.spark:spark-sql-kafka-0-10_2.13:{pyspark.__version__}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-seconds", type=int, default=900)
    parser.add_argument("--trigger", default="5 seconds")
    args = parser.parse_args(argv)

    from pyspark.sql import SparkSession

    if hasattr(time, "tzset"):  # Spark hands timestamps to Python in local time: use UTC
        os.environ["TZ"] = "UTC"
        time.tzset()
    s = get_settings()
    out = s.data_dir / "stream"
    out.mkdir(parents=True, exist_ok=True)
    spark = (
        SparkSession.builder.appName("airtrace-stream")
        .master("local[*]")
        .config("spark.jars.packages", kafka_package())
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    raw = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", BOOTSTRAP)
        .option("subscribePattern", READINGS_PATTERN)
        .option("startingOffsets", "latest")
        .load()
    )
    # live readings are stamped with the model's hour, up to an hour old: allow for that
    readings = parse_readings(raw).withWatermark("event_ts", "70 minutes")

    # one query per window length (Spark runs each streaming aggregation in its own query)
    queries = []
    for minutes in WINDOWS:
        sink = AlertSink(out, out / "alert_state.json", alerts=(minutes == 15))
        queries.append(
            rolling(readings, minutes)
            .writeStream.outputMode("update")
            .foreachBatch(sink)
            .option("checkpointLocation", str(out / f"_checkpoint_{minutes}min"))
            .trigger(processingTime=args.trigger)
            .queryName(f"rolling_{minutes}min")
            .start()
        )
    log.info("Streaming started; running for %d s", args.run_seconds)
    print("STREAM READY", flush=True)
    t0 = time.monotonic()
    while time.monotonic() - t0 < args.run_seconds and all(q.isActive for q in queries):
        time.sleep(5)
    failed = [q for q in queries if q.exception()]
    for q in failed:
        log.error("Query %s failed: %s", q.name, q.exception())
    for q in queries:
        progress = q.recentProgress or []
        rows_in = sum(p.get("numInputRows", 0) for p in progress)
        log.info(
            "%s: %d micro-batches seen recently, %d input rows", q.name, len(progress), rows_in
        )
        q.stop()
    spark.stop()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
