"""Tests for the Bronze -> Silver Spark transformations (Module 3).

Each test builds a tiny DataFrame by hand, so a failure points at exactly one
rule. Spark starts once per test session (about 10 s), then each test is fast.
"""

import json
from datetime import UTC, datetime

import pytest

pytest.importorskip("pyspark")

from pyspark.sql import functions as F  # noqa: E402

from airtrace.silver import transforms as T  # noqa: E402
from airtrace.silver.spark import get_spark  # noqa: E402


@pytest.fixture(scope="session")
def spark():
    s = get_spark("airtrace-tests", cores="2", memory="1g")
    s.sparkContext.setLogLevel("ERROR")
    yield s
    s.stop()


def from_json(spark, docs):
    return spark.read.json(spark.sparkContext.parallelize([json.dumps(d) for d in docs]))


def ts(s):
    """A UTC instant. (Naive datetimes would be read as the laptop's local time.)"""
    return datetime.fromisoformat(s).replace(tzinfo=UTC)


def hour(df, col="ts_utc"):
    """UTC hour computed inside Spark, so Python's local time zone can't shift it."""
    return df.withColumn("_h", F.hour(col))


# ---------------------------------------------------------------- Open-Meteo


def om_doc(fetched, times, pm, codes=("LHE", "KHI")):
    return {
        "_meta": {"fetched_at": fetched, "request": {"city_codes": list(codes)}},
        "response": [
            {"hourly": {"time": times, "pm2_5": pm}},
            {"hourly": {"time": times, "pm2_5": [v * 2 if v else v for v in pm]}},
        ],
    }


def test_parse_open_meteo_maps_cities_by_position(spark):
    raw = from_json(
        spark,
        [
            om_doc(
                "2026-12-11T12:00:00+00:00",
                ["2026-12-11T10:00", "2026-12-11T11:00"],
                [100.0, 110.0],
            )
        ],
    )
    rows = {(r.city_code, r._h): r.pm2_5 for r in hour(T.parse_open_meteo(raw, "x")).collect()}
    assert rows == {("LHE", 10): 100.0, ("LHE", 11): 110.0, ("KHI", 10): 200.0, ("KHI", 11): 220.0}


def test_split_analysis_and_forecast_with_lead_time(spark):
    times = ["2026-12-11T11:00", "2026-12-11T12:00", "2026-12-11T13:00", "2026-12-12T12:00"]
    raw = from_json(spark, [om_doc("2026-12-11T12:00:00+00:00", times, [1.0, 2.0, 3.0, 4.0])])
    analysis, fc = T.split_analysis_forecast(T.parse_open_meteo(raw, "x"))
    assert analysis.where("city_code='LHE'").count() == 2  # 11:00 and 12:00 (not after fetch)
    leads = sorted(r.lead_hours for r in fc.where("city_code='LHE'").collect())
    assert leads == [1, 24]


def test_deduplicate_keeps_latest_fetch(spark):
    df = spark.createDataFrame(
        [
            ("LHE", ts("2026-12-11T10:00"), ts("2026-12-11T12:00"), 1.0),
            ("LHE", ts("2026-12-11T10:00"), ts("2026-12-11T18:00"), 2.0),
            ("KHI", ts("2026-12-11T10:00"), ts("2026-12-11T12:00"), 3.0),
        ],
        "city_code string, ts_utc timestamp, fetched_at timestamp, pm2_5 double",
    )
    out = T.deduplicate(df, ["city_code", "ts_utc"], [F.col("fetched_at").desc()])
    assert {(r.city_code, r.pm2_5) for r in out.collect()} == {("LHE", 2.0), ("KHI", 3.0)}


def test_complete_hourly_fills_short_gaps_only(spark):
    hours = {0: 10.0, 3: 40.0, 9: 90.0}  # gap of 2 h (1,2) and gap of 5 h (4..8)
    df = spark.createDataFrame(
        [("LHE", ts(f"2026-12-11T{h:02d}:00"), v) for h, v in hours.items()],
        "city_code string, ts_utc timestamp, pm2_5 double",
    )
    out = {r._h: r for r in hour(T.complete_hourly(df, "city_code", ["pm2_5"])).collect()}
    assert len(out) == 10  # every hour 0..9 now exists
    assert out[1].pm2_5 == pytest.approx(20.0) and out[2].pm2_5 == pytest.approx(30.0)
    assert out[1].is_imputed and not out[1].is_missing
    assert out[5].pm2_5 is None and out[5].is_missing  # 5-hour gap is not invented
    assert not out[0].is_imputed and not out[0].is_missing


def test_is_imputed_only_when_a_value_was_actually_filled(spark):
    # pm2_5 is complete; ozone is empty for a long stretch (never filled)
    rows = [
        ("LHE", ts(f"2026-12-11T{h:02d}:00"), 10.0, 5.0 if h in (0, 9) else None) for h in range(10)
    ]
    df = spark.createDataFrame(
        rows, "city_code string, ts_utc timestamp, pm2_5 double, ozone double"
    )
    out = hour(T.complete_hourly(df, "city_code", ["pm2_5", "ozone"])).collect()
    assert not any(r.is_imputed for r in out)
    assert not any(r.is_missing for r in out)  # pm2_5 is still there


# ---------------------------------------------------------------- FIRMS

VIIRS_COLS = ", ".join(
    f"{c} string"
    for c in (
        "latitude longitude bright_ti4 acq_date acq_time "
        "satellite confidence frp daynight file_path"
    ).split()
)


def test_parse_firms_viirs_and_prefers_sp_over_nrt(spark):
    raw = spark.createDataFrame(
        [
            (
                "31.5",
                "74.3",
                "330.1",
                "2025-11-01",
                "845",
                "N20",
                "h",
                "12.5",
                "D",
                "x/firms_history/instrument=VIIRS_NOAA20/VIIRS_NOAA20_SP__2025-11-01_2025-11-05.csv.gz",
            ),
            (
                "31.5",
                "74.3",
                "330.1",
                "2025-11-01",
                "845",
                "N20",
                "n",
                "12.5",
                "D",
                "x/firms/ingest_date=2025-11-02/VIIRS_NOAA20_NRT__20251102T031500Z.csv.gz",
            ),
        ],
        VIIRS_COLS,
    )
    fires = T.parse_firms(raw, "viirs")
    r = fires.withColumn("_t", F.date_format("acq_ts_utc", "yyyy-MM-dd HH:mm")).first()
    assert r.instrument == "VIIRS_NOAA20" and r._t == "2025-11-01 08:45"
    assert r.acq_month == "2025-11"
    out = T.dedup_fires(fires).collect()
    assert len(out) == 1 and out[0].product == "SP" and out[0].confidence == "high"


def test_modis_confidence_bands(spark):
    raw = spark.createDataFrame(
        [
            (c, "30.0", "70.0", "320", "2025-11-01", "0510", "T", "5", "D", "MODIS_SP__a.csv.gz")
            for c in ("10", "50", "95")
        ],
        ", ".join(
            f"{c} string"
            for c in (
                "confidence latitude longitude brightness acq_date acq_time "
                "satellite frp daynight file_path"
            ).split()
        ),
    )
    assert [r.confidence for r in T.parse_firms(raw, "modis").collect()] == [
        "low",
        "nominal",
        "high",
    ]


def test_haversine_and_bearing_lahore_to_islamabad(spark):
    df = spark.createDataFrame(
        [(31.5204, 74.3587, 33.6844, 73.0479)], "a double, b double, c double, d double"
    )
    r = df.select(
        T.haversine_km(F.col("a"), F.col("b"), F.col("c"), F.col("d")).alias("km"),
        T.bearing_deg(F.col("a"), F.col("b"), F.col("c"), F.col("d")).alias("deg"),
    ).first()
    assert 260 < r.km < 280  # real distance is about 270 km
    assert 320 < r.deg < 345  # Islamabad is north-north-west of Lahore


def test_fires_near_cities_filters_distance_and_bands(spark):
    cities = spark.createDataFrame(
        [("LHE", 31.5204, 74.3587)], "city_code string, city_lat double, city_lon double"
    )
    fires = spark.createDataFrame(
        [("near", 31.60, 74.40), ("mid", 32.20, 74.36), ("far", 24.86, 67.00)],
        "fire_id string, lat double, lon double",
    ).select(
        "*",
        F.lit(None).cast("timestamp").alias("acq_ts_utc"),
        F.lit("2025-11").alias("acq_month"),
        F.lit(1.0).alias("frp_mw"),
        F.lit("high").alias("confidence"),
        F.lit("VIIRS_NOAA20").alias("instrument"),
    )
    out = {r.fire_id: r for r in T.fires_near_cities(fires, cities).collect()}
    assert set(out) == {"near", "mid"}  # Karachi-area fire is > 300 km away
    assert out["near"].distance_band == "0-50" and out["mid"].distance_band == "50-100"
    assert out["mid"].bearing_deg == pytest.approx(0, abs=1)  # due north


# ---------------------------------------------------------------- OpenAQ


def oaq_hour(t, v, units="µg/m³"):
    return {
        "value": v,
        "parameter": {"units": units},
        "period": {"datetimeFrom": {"utc": t}},
        "coverage": {"percentComplete": 100.0},
    }


def test_openaq_live_and_history_cleaned_and_deduplicated(spark):
    live = from_json(
        spark,
        [
            {
                "_meta": {"fetched_at": "2026-12-11T15:00:00+00:00"},
                "response": [
                    {
                        "sensor_id": 7,
                        "location_id": 70,
                        "status": "ok",
                        "body": {
                            "results": [
                                oaq_hour("2026-12-11T10:00:00Z", 80.0),
                                oaq_hour("2026-12-11T11:00:00Z", -5.0),
                            ]
                        },
                    },
                    {
                        "sensor_id": 8,
                        "location_id": 80,
                        "status": "error",
                        "error": "HTTPError 500",
                    },
                ],
            }
        ],
    )
    hist = from_json(
        spark,
        [
            {
                "_meta": {
                    "fetched_at": "2026-12-11T09:00:00+00:00",
                    "request": {"path": "/sensors/7/hours", "location_id": 70},
                },
                "response": {
                    "results": [
                        oaq_hour("2026-12-11T10:00:00Z", 75.0),
                        oaq_hour("2026-12-11T09:00:00Z", 60.0),
                    ]
                },
            }
        ],
    )
    hours = T.parse_openaq_live(live).unionByName(T.parse_openaq_history(hist))
    out = {(r.sensor_id, r._h): r.pm2_5 for r in hour(T.clean_openaq(hours)).collect()}
    # 10:00 came twice: the later fetch (live, 80) wins; the negative value is dropped
    assert out == {(7, 10): 80.0, (7, 9): 60.0}


def test_openaq_sensor_gets_nearest_city_within_25km(spark):
    cities = spark.createDataFrame(
        [("LHE", 31.52, 74.36), ("ISB", 33.68, 73.05)],
        "city_code string, city_lat double, city_lon double",
    )
    locs = from_json(
        spark,
        [
            {
                "_meta": {"fetched_at": "2026-12-11T15:00:00+00:00"},
                "response": [
                    {
                        "id": 1,
                        "name": "Model Town",
                        "coordinates": {"latitude": 31.49, "longitude": 74.31},
                        "provider": {"name": "AirGradient"},
                        "isMonitor": False,
                        "sensors": [
                            {"id": 11, "parameter": {"name": "pm25"}},
                            {"id": 12, "parameter": {"name": "pm10"}},
                        ],
                    },
                    {
                        "id": 2,
                        "name": "Far away",
                        "coordinates": {"latitude": 28.0, "longitude": 70.0},
                        "provider": {"name": "X"},
                        "is_monitor": True,  # new snake_case name (OpenAQ, Dec 2026)
                        "sensors": [{"id": 21, "parameter": {"name": "pm25"}}],
                    },
                ],
            }
        ],
    )
    out = {r.sensor_id: r for r in T.parse_openaq_sensors(locs, cities).collect()}
    assert set(out) == {11, 21}  # pm10 sensor excluded
    assert out[11].city_code == "LHE" and out[11].distance_to_city_km < 10
    assert out[21].city_code is None  # nearest city is > 25 km away
    assert out[11].is_monitor is False and out[21].is_monitor is True  # both name styles
