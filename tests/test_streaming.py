"""Module 2: alert rules, messages, simulator and the Spark window logic (no Kafka needed:
the same functions run on a batch DataFrame)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest

from airtrace.streaming.alerts import AlertState, format_message, level_of
from airtrace.streaming.producer import Simulator
from airtrace.streaming.report import build_report
from airtrace.streaming.stream_job import trailing_windows

T0 = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("pm", "level"),
    [(0, 0), (9.0, 0), (9.1, 1), (35.5, 2), (55.4, 2), (55.5, 3), (125.5, 4), (300, 5)],
)
def test_epa_levels(pm, level):
    assert level_of(pm) == level


def test_alerts_fire_on_rises_not_on_every_batch():
    s = AlertState()
    assert s.decide("LHE", 40, T0) is None  # below the alert levels
    assert s.decide("LHE", 80, T0) == "alert"  # Unhealthy
    assert s.decide("LHE", 90, T0 + timedelta(minutes=1)) is None  # same level: quiet
    assert s.decide("LHE", 150, T0 + timedelta(minutes=2)) == "alert"  # rose to Very unhealthy
    assert s.decide("LHE", 150, T0 + timedelta(hours=1)) is None
    assert s.decide("LHE", 150, T0 + timedelta(hours=4)) == "alert"  # reminder after cool-down
    assert s.decide("LHE", 20, T0 + timedelta(hours=5)) == "all_clear"
    assert s.decide("LHE", 20, T0 + timedelta(hours=6)) is None
    assert s.decide("LHE", 70, T0 + timedelta(hours=7)) == "alert"  # a new episode
    assert s.decide("KHI", 70, T0) == "alert"  # cities are independent


def test_hovering_at_the_threshold_does_not_flap():
    # First streaming run: Abbottabad got "alert" at 56 and "all clear" at 55, 5 s apart.
    s = AlertState()
    assert s.decide("ABT", 56, T0) == "alert"
    assert s.decide("ABT", 55, T0 + timedelta(seconds=5)) is None  # within 10 %: same level
    assert s.decide("ABT", 51, T0 + timedelta(minutes=1)) is None
    assert s.decide("ABT", 49, T0 + timedelta(minutes=2)) == "all_clear"  # clearly better
    s2 = AlertState()
    s2.decide("LHE", 130, T0)  # Very unhealthy (from 125.5)
    assert s2.decide("LHE", 120, T0 + timedelta(minutes=1)) is None  # 120 > 113: holds
    assert s2.decide("LHE", 140, T0 + timedelta(minutes=2)) is None  # no repeat alert


def test_state_survives_a_restart():
    s = AlertState()
    s.decide("LHE", 150, T0)
    again = AlertState.from_dict(json.loads(json.dumps(s.to_dict())))
    assert again.decide("LHE", 150, T0 + timedelta(minutes=5)) is None


def test_message_is_bilingual_with_advice():
    alert = {"kind": "alert", "level": 5, "pm25_15min": 301.4}
    text = format_message(alert, "Lahore", "لاہور")
    assert "لاہور" in text and "خطرناک" in text and "گھر کے اندر" in text  # Urdu part
    assert "Lahore air quality: Hazardous" in text and "301" in text  # English part
    assert text.index("لاہور") < text.index("Lahore")  # Urdu first
    clear = format_message({"kind": "all_clear", "pm25_15min": 20}, "Lahore", "لاہور")
    assert "improved" in clear and "بہتر" in clear


def test_simulated_smog_episode_reaches_hazardous():
    sim = Simulator({"LHE": 60.0, "KHI": 40.0})
    sim.start_smog("LHE", at=10)
    rows = []
    for t in range(0, 300, 5):
        rows = sim.step(t)
    lhe = [r["pm25"] for r in rows if r["city_code"] == "LHE"]
    khi = [r["pm25"] for r in rows if r["city_code"] == "KHI"]
    assert min(lhe) > 225.5 and max(khi) < 100
    assert {r["source"] for r in rows} == {"simulated"} and len(rows) == 6  # 3 per city


def test_trailing_window_is_the_one_covering_the_last_15_minutes():
    newest = datetime(2026, 12, 12, 9, 7, 30)
    rows = [
        {"city_code": "LHE", "window_end": datetime(2026, 12, 12, 9, m), "last_event_ts": newest}
        for m in range(8, 23)  # 15 sliding windows contain the 09:07:30 reading
    ]
    chosen = trailing_windows(rows)["LHE"]
    assert chosen["window_end"] == datetime(2026, 12, 12, 9, 8)  # window 08:53-09:08


def test_report_checks_the_60_second_target():
    fast = [
        {
            "city_code": "LHE",
            "kind": "alert",
            "level": 5,
            "pm25_15min": 300,
            "latency_s": 9.5,
            "delivery": "dry_run",
        }
    ]
    text, ok = build_report(fast, 100, expect_alert=True)
    assert ok and "met" in text
    slow = [dict(fast[0], latency_s=75.0)]
    assert build_report(slow, 100, expect_alert=True)[1] is False
    assert build_report([], 100, expect_alert=True)[1] is False


def test_spark_rolling_average_on_a_batch_frame():
    pytest.importorskip("pyspark")
    from airtrace.silver.spark import get_spark
    from airtrace.streaming.stream_job import parse_readings, rolling

    spark = get_spark()
    msgs = [
        {
            "sensor_id": f"s{i % 3}",
            "city_code": "LHE",
            "pm25": float(v),
            "source": "simulated",
            "event_ts": f"2026-12-12T09:{i:02d}:00Z",
            "produced_at": f"2026-12-12T09:{i:02d}:01Z",
        }
        for i, v in enumerate([100, 110, 120, 130, 140])
    ] + [{"city_code": "LHE", "pm25": None, "event_ts": "2026-12-12T09:00:00Z"}]  # dropped
    raw = spark.createDataFrame(
        [(json.dumps(m).encode(), datetime(2026, 12, 12, 9, 10)) for m in msgs],
        "value binary, timestamp timestamp",
    )
    readings = parse_readings(raw)
    assert readings.count() == 5
    w = {r["window_end"].minute: r for r in rolling(readings, 15).collect()}
    # the window 08:50-09:05 holds the readings of 09:00 to 09:04
    assert w[5]["pm25_avg"] == 120.0 and w[5]["readings"] == 5 and w[5]["sensors"] == 3
