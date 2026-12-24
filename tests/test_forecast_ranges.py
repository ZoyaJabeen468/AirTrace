"""P0.3 step 5: ranges from past errors, and the track record on the city page."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from airtrace.forecast import ranges as rg

DASH = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASH))

import forecast_rules as fr  # noqa: E402
from i18n import STR  # noqa: E402

DAY = pd.Timedelta(days=1)


def rows(start="2026-01-01", end="2026-12-19", spread=0.3, city="LHE", **over):
    """One forecast a day of 100; observed / forecast is spread evenly around 1, in an order
    that is the same every 10 days."""
    d = pd.date_range(start, end)
    step = np.array([0, 5, 2, 7, 4, 9, 1, 6, 3, 8])[np.arange(len(d)) % 10]
    base = {
        "forecast_set": "backtest", "view": "only", "model": "combined", "city_code": city,
        "issue_date": d, "target_date": d + DAY, "lead_day": 1,
        "week": d - pd.to_timedelta(d.day_of_week, unit="D"), "predicted_pm25": 100.0,
        "observed_pm25": 100 * (1 + spread * (step - 4.5) / 4.5), "display_state": "complete",
    }  # fmt: skip
    return pd.DataFrame(base | over)


def live_rows(n, observed):
    return rows("2026-12-21", pd.Timestamp("2026-12-21") + (n - 1) * DAY, forecast_set="live",
                view="latest", observed_pm25=observed)  # fmt: skip


def one(d):
    r = rg.forecast_ranges(d)
    assert len(r) == 1
    return r.iloc[0]


# ---------------------------------------------------------------- the range and its check


def test_range_holds_about_eight_in_ten():
    r = one(rows())
    assert r["status"] == "shown" and r["tested_within_pct"] == pytest.approx(
        80, abs=3
    )  # ten distinct values: ties
    assert r["low_ratio"] < 1 < r["high_ratio"]


def test_held_out_months_are_judged_by_earlier_days_only():
    d = rows()
    changed = d.copy()
    late = changed["issue_date"] >= "2026-10-01"
    changed.loc[late, "observed_pm25"] = 900.0  # a very different autumn
    a, b = rg.held_out(d), rg.held_out(changed)
    before = a["issue_date"] < "2026-10-01"
    assert a.loc[before, "within"].equals(b.loc[before, "within"])  # earlier months unmoved
    october = b["issue_date"].dt.month == 10
    assert october.any() and not b.loc[october, "within"].any()  # and October was a surprise


def test_a_bad_smog_season_is_not_hidden_by_a_good_summer():
    d = rows()
    fall = d["issue_date"].dt.month >= 10
    hit = fall & (np.arange(len(d)) % 5 < 2)  # 2 in 5 autumn days far outside
    d.loc[hit, "observed_pm25"] = 400.0
    r = one(d)
    assert r["oct_dec_within_pct"] < rg.SMOG_MIN_PCT and r["status"] == "failed_check"
    assert np.isnan(r["low_ratio"]) and np.isnan(r["high_ratio"])  # nothing to misuse


@pytest.mark.parametrize(
    ("inside", "status"), [(74, "failed_check"), (75, "shown"), (90, "shown"), (91, "failed_check")]
)
def test_limits_of_the_check(inside, status):
    t = rows("2026-10-01", "2026-12-19").iloc[:80]
    t = pd.concat([t, t.iloc[:20]]).assign(within=np.arange(100) < inside)
    assert rg.decide(t, t.iloc[0:0]) == status


def test_too_few_forecasts_or_no_autumn_gives_no_range():
    assert one(rows("2026-11-15"))["status"] == "too_few"
    assert one(rows(end="2026-09-30"))["status"] == "too_few"  # never tested in smog season


def test_only_complete_inputs_and_our_published_forecast_count():
    d = rows()
    stale = rows(display_state="stale", observed_pm25=900.0)
    other = rows(model="lstm", observed_pm25=900.0)
    pd.testing.assert_series_equal(one(d), one(pd.concat([d, stale, other], ignore_index=True)))


def test_the_untouched_period_never_moves_a_range():
    d = rows()
    later = rows("2026-12-20", "2027-01-31", observed_pm25=900.0)  # backtest rows after the cut
    a, b = one(d), one(pd.concat([d, later], ignore_index=True))
    pd.testing.assert_series_equal(a, b)
    c = one(pd.concat([d, live_rows(30, 900.0)], ignore_index=True))
    assert c["low_ratio"] == a["low_ratio"] and c["high_ratio"] == a["high_ratio"]
    assert c["live_forecasts"] == 30 and c["live_within_pct"] == 0
    assert c["status"] == "shown"  # 30 live forecasts are too few to judge


def test_a_range_that_fails_on_enough_real_forecasts_is_no_longer_shown():
    d = rows()
    assert one(pd.concat([d, live_rows(50, 900.0)]))["status"] == "failed_live"
    assert one(pd.concat([d, live_rows(50, 100.0)]))["status"] == "shown"


def test_no_scored_rows_gives_an_empty_table():
    assert rg.forecast_ranges(pd.DataFrame()).empty
    assert rg.forecast_ranges(live_rows(5, 100.0)).empty


# ---------------------------------------------------------------- the city page


def skill_row(lead=1, evidence="better_than_persistence", city="LHE", **over):
    return {"forecast_set": "backtest", "view": "only", "city_code": city, "model": "combined",
            "lead_day": lead, "mae": 15.0, "persistence_mae": 17.4, "evidence": evidence,
            **over}  # fmt: skip


def range_row(lead=1, status="shown", city="LHE"):
    ok = status == "shown"
    return {"city_code": city, "model": "combined", "lead_day": lead, "status": status,
            "low_ratio": 0.7 if ok else np.nan, "high_ratio": 1.25 if ok else np.nan}  # fmt: skip


def test_past_results_use_the_backtest_and_survive_missing_tables():
    skill = pd.DataFrame([skill_row(), skill_row(forecast_set="live", mae=99.0)])
    p = fr.past_results(skill, pd.DataFrame([range_row()]), "LHE")
    assert p[1]["mae"] == 15.0 and fr.past_range(200, p[1]) == (140.0, 250.0)
    assert fr.past_results(None, None, "LHE") == {}
    assert fr.past_results(skill, None, "KHI") == {}
    assert fr.past_range(200, {}) is None
    assert fr.past_range(200, range_row(status="failed_check")) is None


def script(dash, data, lang):
    import sys

    import pandas as pd
    import streamlit as st

    sys.path.insert(0, dash)
    st.session_state["lang"] = lang
    import forecast_rules as fr
    import views.city as city

    past = fr.past_results(
        pd.read_parquet(data + "/skill.parquet"), pd.read_parquet(data + "/ranges.parquet"), "LHE"
    )
    fc = pd.read_parquet(data + "/fc.parquet")
    city.forecast_section(fc, "LHE", pd.Timestamp("2026-12-24"), {}, {}, past)


def page(tmp_path, status="complete", age=0, skill=None, ranges=None, lang="en"):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    issue = pd.Timestamp("2026-12-23")
    fc = [{"model": m, "city_code": "LHE", "issue_date": issue, "target_date": issue + k * DAY,
           "lead_day": k, "predicted_pm25": 200.0,
           "issued_at_utc": pd.Timestamp("2026-12-24 10:35"),
           "truth_latest_date": issue - age * DAY, "truth_age_days": age,
           "input_day_status": status} for m in ("combined", "cams") for k in (1, 2)]  # fmt: skip
    pd.DataFrame(fc).to_parquet(tmp_path / "fc.parquet")
    pd.DataFrame(skill or [skill_row(1), skill_row(2)]).to_parquet(tmp_path / "skill.parquet")
    pd.DataFrame(ranges or [range_row(1), range_row(2)]).to_parquet(tmp_path / "ranges.parquet")
    at = AppTest.from_function(
        script, kwargs={"dash": str(DASH), "data": tmp_path.as_posix(), "lang": lang}
    )
    at.run(timeout=30)
    assert not at.exception, at.exception
    cards = [m.value for m in at.markdown if "aq-card" in m.value]
    return cards, " ".join(c.value for c in at.caption)


def plain(s):
    return s.replace("\u2066", "").replace("\u2069", "")


def test_city_page_shows_range_and_track_record(tmp_path):
    cards, captions = page(tmp_path)
    assert len(cards) == 2
    for c in map(plain, cards):
        assert "Range from past tests: 140 to 250" in c
        assert "(simply repeating the last sensor day: 17): our forecast was closer" in c
        assert c.count("Range from past tests") == 1  # never on the computer estimate
    assert "not a guarantee" in captions and "often fewer in smog season" in captions
    assert "%" not in "".join(cards).split("</h3>")[1].replace("100%", "")  # no confidence figure


def test_city_page_says_why_there_is_no_range(tmp_path):
    cards, captions = page(
        tmp_path,
        skill=[skill_row(1, "no_clear_difference"), skill_row(2, "insufficient")],
        ranges=[range_row(1, "failed_check"), range_row(2, "too_few")],
    )
    assert "did not pass our check" in cards[0] and "no clear difference" in cards[0]
    assert "Too few past forecasts here" in cards[1] and "Average miss" not in cards[1]
    assert "Range from past tests" not in "".join(cards) and "guarantee" not in captions


@pytest.mark.parametrize(("status", "age"), [("partial", 1), ("stale", 2), ("not_recorded", None)])
def test_past_results_are_not_attached_to_forecasts_from_incomplete_data(tmp_path, status, age):
    cards, captions = page(tmp_path, status, age or 0)
    assert "past tests" not in "".join(cards) and "not shown for this one" in captions


def test_withheld_forecast_gets_no_range_and_no_track_record(tmp_path):
    cards, captions = page(tmp_path, "stale", 18)
    assert "withheld" in cards[0]
    assert "past" not in "".join(cards) and "not shown for this one" not in captions


def test_city_page_in_urdu(tmp_path):
    cards, captions = page(tmp_path, lang="ur")
    assert "ماضی کی جانچ سے حد: 140 سے 250 تک" in plain(cards[0])
    assert "ضمانت نہیں" in captions


def test_texts_exist_in_both_languages_and_promise_nothing():
    keys = [k for k in STR if k.startswith(("fc_range", "fc_record"))]
    for e in ("better_than_persistence", "worse_than_persistence", "no_clear_difference",
              "insufficient"):  # fmt: skip
        assert f"fc_record_{e}" in keys
    for k in keys:
        en, urdu = STR[k]
        assert en and urdu and en != urdu
        for word in ("confident", "confidence", "probability", "accurate", "reliable"):
            assert word not in en.lower()
