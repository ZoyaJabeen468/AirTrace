"""P0-2: every number says what it is (measured, calibrated, partly estimated, computer
estimate, no data) and how fresh it is. Covers the dashboard's pure logic
(dashboard/provenance.py) and the guarantees the dbt models must keep; the dbt models'
own unit tests (dbt/models/gold/_unit_tests.yml) run on every `dbt build`."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))

import provenance as pv  # noqa: E402

NOW = pd.Timestamp("2026-12-20 12:00", tz="UTC")
GOLD = ROOT / "dbt" / "models" / "gold"


def day(rows):
    return pd.DataFrame(rows, columns=["city_code", "pm25_best_mean", "pm25_provenance"])


# ---------------------------------------------------------------- provenance labels


def test_older_exports_get_a_provenance_from_their_source():
    old = pd.DataFrame(
        {
            "pm25_best_mean": [50.0, 60.0, 70.0, 80.0, None],
            "pm25_best_source": ["reference", "sensors", "mixed", "cams_national", None],
        }
    )
    out = pv.ensure_provenance(old)
    assert list(out["pm25_provenance"]) == [
        "measured",
        "measured",
        "mixed",
        "estimated",
        "unavailable",
    ]


def test_a_day_without_a_value_is_never_labelled_as_measured():
    d = pd.DataFrame({"pm25_best_mean": [None, 40.0], "pm25_provenance": ["measured", "bogus"]})
    out = pv.ensure_provenance(d)
    assert list(out["pm25_provenance"]) == ["unavailable", "unavailable"]


def test_sensor_kinds():
    assert pv.is_sensor("measured") and pv.is_sensor("calibrated")
    for kind in ("mixed", "estimated", "unavailable", None):
        assert not pv.is_sensor(kind)


def test_every_kind_has_words_in_english_and_urdu():
    import i18n

    for kind in pv.KINDS:
        en, ur = i18n.STR["prov_" + kind]
        assert en and re.search(r"[\u0600-\u06ff]", ur)
    for level in ("fresh", "delayed", "stale", "unavailable"):
        assert "fresh_" + level in i18n.STR
    assert "sensors_limited" in i18n.SOURCES


def test_calibrated_is_never_called_reference_grade():
    import i18n

    words = " ".join(i18n.STR["prov_calibrated"] + i18n.STR["calibrated_note"]).lower()
    assert "not official monitors" in words
    assert "reference" not in words and "official monitor:" not in words


# ---------------------------------------------------------------- freshness


@pytest.mark.parametrize(
    ("hours_old", "expected"),
    [
        (0, "fresh"),
        (16, "fresh"),
        (16.5, "delayed"),
        (28, "delayed"),
        (29, "stale"),
        (7 * 24, "stale"),
        (7 * 24 + 1, "unavailable"),
    ],
)
def test_freshness_levels(hours_old, expected):
    assert pv.freshness(NOW - pd.Timedelta(hours=hours_old), NOW) == expected


@pytest.mark.parametrize("bad", [None, pd.NaT, float("nan"), "not a time", ""])
def test_missing_or_invalid_timestamps_are_unavailable(bad):
    assert pv.freshness(bad, NOW) == "unavailable"


def test_a_timestamp_in_the_future_is_invalid_but_clock_skew_is_tolerated():
    assert pv.freshness(NOW + pd.Timedelta(hours=5), NOW) == "unavailable"
    assert pv.freshness(NOW + pd.Timedelta(minutes=20), NOW) == "fresh"


def test_freshness_uses_utc_for_naive_and_other_time_zones():
    naive = pd.Timestamp("2026-12-20 00:00")  # read as UTC: 12 h old
    pkt = pd.Timestamp("2026-12-20 05:00", tz="Asia/Karachi")  # = 00:00 UTC
    assert pv.age_hours(naive, NOW) == pytest.approx(12)
    assert pv.age_hours(pkt, NOW) == pytest.approx(12)


# ---------------------------------------------------------------- ranking and map


TODAY = day(
    [
        ("KSR", 168.0, "estimated"),
        ("GRW", 218.0, "measured"),
        ("LHE", 160.0, "calibrated"),
        ("HDD", 100.0, "mixed"),
        ("SGD", None, "unavailable"),
    ]
)


def test_ranking_is_worst_first_with_missing_values_last():
    assert list(pv.ranking(TODAY)["city_code"]) == ["GRW", "KSR", "LHE", "HDD", "SGD"]


def test_sensor_only_ranking_drops_estimates_and_mixed_days():
    assert list(pv.ranking(TODAY, sensor_only=True)["city_code"]) == ["GRW", "LHE"]


def test_coverage_counts():
    assert pv.coverage(TODAY) == {
        "sensor": 2,
        "mixed": 1,
        "estimated": 1,
        "unavailable": 1,
        "total": 5,
    }


def test_map_never_draws_an_estimate_like_a_measurement():
    red = [255, 0, 0]
    measured_fill, _, _ = pv.map_style("measured", red)
    calibrated_fill, _, _ = pv.map_style("calibrated", red)
    mixed_fill, mixed_line, _ = pv.map_style("mixed", red)
    est_fill, est_line, est_w = pv.map_style("estimated", red)
    assert measured_fill == calibrated_fill == [255, 0, 0, 235]
    assert 0 < mixed_fill[3] < measured_fill[3] and mixed_line == red
    assert est_fill[3] == 0 and est_line == red and est_w > 2  # an empty ring
    none_fill, _, _ = pv.map_style("unavailable", red)
    assert none_fill[3] == 0


# ---------------------------------------------------------------- historical charts


def test_trend_shows_missing_days_as_gaps_and_fills_nothing():
    d = pd.DataFrame(
        {
            "local_date": pd.to_datetime(["2026-12-01", "2026-12-02", "2026-12-05"]),
            "pm25_best_mean": [50.0, 60.0, 70.0],
            "pm25_provenance": ["measured", "estimated", "mixed"],
        }
    )
    out = pv.trend_points(d, "2026-12-01", "2026-12-06")
    assert len(out) == 6  # every calendar day is there
    gaps = out[out["local_date"].isin(pd.to_datetime(["2026-12-03", "2026-12-04", "2026-12-06"]))]
    assert gaps["pm25_best_mean"].isna().all()  # not interpolated
    assert (gaps["pm25_provenance"] == "unavailable").all()
    assert list(out["group"].iloc[[0, 1, 4]]) == ["sensor", "estimated", "mixed"]
    assert out["pm25_best_mean"].sum() == 180.0  # no value was invented


def test_trend_keeps_the_provenance_of_each_day():
    d = pd.DataFrame(
        {
            "local_date": pd.to_datetime(["2026-12-01", "2026-12-02"]),
            "pm25_best_mean": [50.0, None],
            "pm25_provenance": ["calibrated", "measured"],
        }
    )
    out = pv.trend_points(d, "2026-12-01", "2026-12-02")
    assert list(out["pm25_provenance"]) == ["calibrated", "unavailable"]


@pytest.mark.parametrize(
    ("kinds", "expected"),
    [
        (["measured"] * 3 + ["estimated"], "sensor"),  # 75 %: sensor
        (["measured"] * 2 + ["estimated"] * 2, "mixed"),
        (["estimated"] * 4, "estimated"),
        (["estimated", "mixed"], "mixed"),
        (["unavailable"], "unavailable"),
    ],
)
def test_period_kind_for_comparisons(kinds, expected):
    d = pd.DataFrame(
        {
            "pm25_best_mean": [None if k == "unavailable" else 10.0 for k in kinds],
            "pm25_provenance": kinds,
        }
    )
    assert pv.period_kind(d) == expected


# ---------------------------------------------------------------- dbt guarantees


def test_forecast_and_reliability_truth_still_needs_three_sensors():
    """The displayed value may use 1-2 sensors; the truth used to judge forecasts, CAMS
    ratios and reliability scores must keep the 3-sensor consensus."""
    sql = (GOLD / "fct_source_comparison_hourly.sql").read_text(encoding="utf-8")
    assert "var('min_lowcost_sensors')" in sql
    project = (ROOT / "dbt" / "dbt_project.yml").read_text(encoding="utf-8")
    assert re.search(r"min_lowcost_sensors:\s*3", project)


def test_abbottabad_regression_is_covered_by_a_dbt_unit_test():
    """Abbottabad had 1-2 sensors most hours and showed only the model. The unit test
    pins: one sensor gives a sensor value (sensors_limited), never the CAMS estimate."""
    tests = (GOLD / "_unit_tests.yml").read_text(encoding="utf-8")
    assert "city_hourly_provenance_tiers" in tests
    assert "ABT" in tests and "sensors_limited" in tests
    assert "city_daily_provenance_needs_75_percent_sensor_hours" in tests
    assert "city_status_counts_and_coverage" in tests


def test_hourly_model_has_the_limited_sensor_tier_before_any_estimate():
    sql = (GOLD / "fct_city_hourly.sql").read_text(encoding="utf-8")
    limited = sql.index("'sensors_limited'")
    for estimate in ("'cams_city'", "'cams_national'"):
        assert limited < sql.index(estimate)


def test_city_status_is_published():
    from airtrace.publish import open_data

    assert "city_status" in open_data.TABLES
    assert open_data.TABLES["city_status"][0] == "fct_city_status"


# ---------------------------------------------------------------- P0-2b


@pytest.mark.parametrize(
    ("kind", "check", "expected"),
    [
        ("measured", "corroborated", "sensor"),
        ("calibrated", "uncorroborated", "sensor"),
        ("measured", "sensors_disagree", "disagree"),
        ("calibrated", "sensors_disagree", "disagree"),
        ("mixed", "sensors_disagree", "mixed"),
        ("estimated", "no_sensor", "estimated"),
        (None, None, "unavailable"),
    ],
)
def test_ranking_never_shows_disagreeing_sensors_as_plain_sensor_data(kind, check, expected):
    assert pv.ranking_kind(kind, check) == expected


def test_older_exports_have_an_unknown_sensor_check():
    out = pv.ensure_provenance(
        pd.DataFrame({"pm25_best_mean": [1.0], "pm25_best_source": ["sensors"]})
    )
    assert out["sensor_check"].isna().all()


def test_disagreement_and_alert_estimate_texts_exist_in_both_languages():
    import i18n

    for key in (
        "cov_disagree",
        "prov_disagree_chip",
        "city_disagree_warn",
        "fc_cams_raw",
        "fc_alert_est",
        "fc_alert_note_city",
        "fc_alert_note_other",
        "banner_est",
    ):
        en, ur = i18n.STR[key]
        assert en and re.search(r"[\u0600-\u06ff]", ur), key


def test_filter_choice_survives_a_language_switch(monkeypatch):
    import ui

    state: dict = {"lang": "en"}
    monkeypatch.setattr(ui.st, "session_state", state)
    options = ["all", "sensor"]
    index, key_en = ui.sticky_choice("rank_filter", options, "all")
    assert index == 0
    ui.remember("rank_filter", "sensor")
    state["lang"] = "ur"
    index, key_ur = ui.sticky_choice("rank_filter", options, "all")
    assert index == 1 and key_ur != key_en  # same choice, a fresh widget for the new label


def test_forecast_inputs_do_not_use_the_new_display_columns():
    """Forecasts learn from the 3-sensor truth and CAMS only: P0-2/P0-2b columns stay out."""
    sql = (GOLD / "fct_forecast_features.sql").read_text(encoding="utf-8")
    for col in ("pm25_best", "pm25_provenance", "sensor_check", "sensor_agreement", "d.*"):
        assert col not in sql
