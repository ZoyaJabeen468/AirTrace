"""P0.3 step 2: forecasts made from stale or unavailable inputs are not shown to the public
as an ordinary "Our forecast". Covers the shared rules (dashboard/forecast_rules.py) and
renders the real city-page forecast section and experts' forecasts page with Streamlit's
AppTest (no server, no network)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

DASH = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASH))

import forecast_rules as fr  # noqa: E402

ISSUE = pd.Timestamp("2026-12-21")
# city: (input_day_status, truth_age_days, truth_latest_date) as forecast/predict.py writes
CASES = {
    "ISB": ("complete", 0, "2026-12-21"),
    "RWP": ("partial", 1, "2026-12-20"),
    "KHI": ("stale", 2, "2026-12-19"),  # exactly 2 days: shown, with a warning
    "QUE": ("stale", 3, "2026-12-18"),  # 3 days: withheld
    "FSD": ("stale", 16, "2026-12-05"),
    "LRK": ("unavailable", None, None),
    "PEW": ("not_recorded", None, None),  # issued before P0.3
}
VALUE = {c: 100.0 + 7 * i for i, c in enumerate(CASES)}  # one distinctive number per city


def forecasts() -> pd.DataFrame:
    rows = []
    for code, (status, age, truth) in CASES.items():
        for lead in (1, 2):
            target = ISSUE + pd.Timedelta(days=lead)
            for model in ("combined", "lightgbm", "lstm"):
                recorded = status != "not_recorded"
                rows.append(
                    {
                        "model": model,
                        "city_code": code,
                        "issue_date": ISSUE,
                        "target_date": target,
                        "lead_day": lead,
                        "predicted_pm25": VALUE[code] + lead + (model != "combined"),
                        "issued_at_utc": pd.Timestamp("2026-12-22 03:20"),
                        "truth_latest_date": pd.Timestamp(truth) if truth else pd.NaT,
                        "truth_age_days": age,
                        "truth_hours_on_issue_day": 24 if recorded else None,
                        "cams_hours_on_issue_day": 24 if recorded else None,
                        "weather_source": "forecast_model" if recorded else None,
                        "input_day_status": status,
                    }
                )
            rows.append(
                {
                    "model": "cams",
                    "city_code": code,
                    "issue_date": ISSUE + pd.Timedelta(days=1),
                    "target_date": target,
                    "lead_day": lead,
                    "predicted_pm25": 50.0 + lead,
                }
            )
    df = pd.DataFrame(rows)
    df["truth_age_days"] = df["truth_age_days"].astype("Int64")
    return df


# ---------------------------------------------------------------- the rules


@pytest.mark.parametrize(
    ("status", "age", "state", "public"),
    [
        ("complete", 0, "complete", True),
        ("partial", 1, "partial", True),
        ("partial", 0, "partial", True),  # evening run: the day was not over
        ("stale", 2, "dated", True),  # exactly 2 days old: shown, warned
        ("stale", 3, "stale", False),  # more than 2 days old: withheld
        ("stale", 16, "stale", False),
        ("stale", None, "stale", False),  # stale without an age: never shown as fresh
        ("unavailable", None, "unavailable", False),
        ("not_recorded", None, "not_recorded", True),  # unknown history, not stale
        (None, None, "not_recorded", True),
        ("something_new", 0, "unknown", True),
    ],
)
def test_display_rules(status, age, state, public):
    assert fr.display_state("combined", status, age) == state
    assert fr.public(state) is public


def test_cams_is_never_judged_by_our_input_rules():
    assert fr.display_state("cams", None, None) == "cams"
    assert fr.display_state("cams", "unavailable", 30) == "cams"
    assert fr.public("cams")


def test_rules_tolerate_pandas_missing_values():
    assert fr.display_state("lstm", pd.NA, pd.NA) == "not_recorded"
    assert fr.display_state("lstm", float("nan"), float("nan")) == "not_recorded"
    assert fr.display_state("lstm", "complete", pd.NA) == "complete"


def test_data_published_before_p03_reads_as_not_recorded():
    old = forecasts()[["model", "city_code", "issue_date", "target_date", "lead_day",
                       "predicted_pm25"]]  # fmt: skip
    out = fr.with_states(old)
    assert set(out.loc[out["model"] != "cams", "display_state"]) == {"not_recorded"}
    assert set(out.loc[out["model"] == "cams", "display_state"]) == {"cams"}


def test_withheld_forecasts_stay_in_the_data_unchanged():
    fc = forecasts()
    out = fr.with_states(fc)
    assert len(out) == len(fc)
    assert out["predicted_pm25"].equals(fc["predicted_pm25"])
    rows, info = fr.city_forecast(fc, "FSD", ISSUE)
    assert info["display_state"] == "stale"
    ours = rows[rows["model"] == "combined"]
    assert list(ours["predicted_pm25"]) == [VALUE["FSD"] + 1, VALUE["FSD"] + 2]
    assert (rows["model"] == "cams").sum() == 2  # CAMS kept beside it


def test_city_states_one_row_per_city():
    s = fr.city_states(forecasts()).set_index("city_code")
    assert len(s) == len(CASES)
    assert s.loc["ISB", "public"] == "shown"
    assert s.loc["RWP", "public"] == s.loc["KHI", "public"] == "warned"
    assert s.loc["QUE", "public"] == s.loc["FSD", "public"] == s.loc["LRK", "public"] == "withheld"
    assert s.loc["PEW", "display_state"] == "not_recorded"
    assert s.loc["PEW", "public"] == "noted"


# ---------------------------------------------------------------- the real pages


def city_script(dash: str, data: str, code: str, lang: str):
    import sys

    import pandas as pd
    import streamlit as st

    sys.path.insert(0, dash)
    st.session_state["lang"] = lang
    import views.city as city

    city.forecast_section(pd.read_parquet(data), code, pd.Timestamp("2026-12-22"), {})


def experts_script(dash: str, data: str, lang: str):
    import sys

    import pandas as pd
    import streamlit as st

    sys.path.insert(0, dash)
    st.session_state["lang"] = lang
    import views.forecasts as page

    tables = {
        "forecasts_latest": pd.read_parquet(data),
        "cities": pd.DataFrame(
            {
                "city_code": ["ISB", "RWP", "KHI", "QUE", "FSD", "LRK", "PEW"],
                "city_name": [
                    "Islamabad",
                    "Rawalpindi",
                    "Karachi",
                    "Quetta",
                    "Faisalabad",
                    "Larkana",
                    "Peshawar",
                ],  # fmt: skip
                "city_name_ur": [
                    "اسلام آباد",
                    "راولپنڈی",
                    "کراچی",
                    "کوئٹہ",
                    "فیصل آباد",
                    "لاڑکانہ",
                    "پشاور",
                ],  # fmt: skip
            }
        ),
        "forecast_scorecard": pd.DataFrame(
            columns=["forecast_set", "city_code", "season", "model", "lead_day", "mae"]
        ),
    }
    page.table = lambda name: tables[name].copy()
    page.has = lambda name: name in tables
    page.render()


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    path = tmp_path_factory.mktemp("fc") / "forecasts_latest.parquet"
    forecasts().to_parquet(path, index=False)
    return str(path)


def run_city(data, code, lang="en"):
    at = AppTest.from_function(
        city_script, kwargs={"dash": str(DASH), "data": data, "code": code, "lang": lang}
    )
    at.run(timeout=30)
    assert not at.exception, at.exception
    cards = " ".join(m.value for m in at.markdown)
    notes = " ".join([w.value for w in at.warning] + [c.value for c in at.caption])
    return cards, notes, at


def test_city_page_shows_a_complete_forecast_normally(data):
    cards, notes, at = run_city(data, "ISB")
    assert f"<b>{VALUE['ISB'] + 1:.0f}</b>" in cards
    assert "Our forecast" in cards and "Computer estimate (CAMS)" in cards
    assert not at.warning
    assert "complete day of data" in notes


def test_city_page_warns_on_a_partial_forecast(data):
    cards, notes, at = run_city(data, "RWP")
    assert f"<b>{VALUE['RWP'] + 1:.0f}</b>" in cards
    assert len(at.warning) == 1
    assert "before a complete day's input data was available" in at.warning[0].value


def test_city_page_shows_two_day_old_inputs_with_a_warning(data):
    cards, notes, at = run_city(data, "KHI")
    assert f"<b>{VALUE['KHI'] + 1:.0f}</b>" in cards
    assert "2 days old" in at.warning[0].value


@pytest.mark.parametrize("code", ["QUE", "FSD"])
def test_city_page_withholds_a_stale_forecast_and_keeps_cams(data, code):
    cards, notes, at = run_city(data, code)
    for lead in (1, 2):
        assert f"{VALUE[code] + lead:.0f}" not in cards  # our number is not shown
    assert "temporarily withheld" in cards
    assert "<b>51</b>" in cards and "<b>52</b>" in cards  # CAMS still there
    assert "more than two days old" in at.warning[0].value
    assert "not a sensor measurement" in notes  # CAMS named for what it is


def test_city_page_withholds_an_unavailable_forecast(data):
    cards, notes, at = run_city(data, "LRK")
    assert f"{VALUE['LRK'] + 1:.0f}" not in cards
    assert "Our forecast (average of A and B): <i>not available</i>" in cards
    assert "required input data was not available" in at.warning[0].value


def test_city_page_keeps_older_forecasts_with_a_not_recorded_note(data):
    cards, notes, at = run_city(data, "PEW")
    assert f"<b>{VALUE['PEW'] + 1:.0f}</b>" in cards  # not treated as stale
    assert not at.warning
    assert "was not recorded when this forecast was issued" in notes


def test_city_page_survives_data_without_any_provenance(tmp_path):
    old = forecasts().drop(columns=list(fr.PROVENANCE))
    path = tmp_path / "old.parquet"
    old.to_parquet(path, index=False)
    cards, notes, _ = run_city(str(path), "FSD")  # stale today, but not recorded then
    assert f"<b>{VALUE['FSD'] + 1:.0f}</b>" in cards
    assert "was not recorded" in notes


def test_city_page_in_urdu(data):
    cards, notes, at = run_city(data, "FSD", lang="ur")
    assert "عارضی طور پر روک دی گئی" in cards
    assert f"{VALUE['FSD'] + 1:.0f}" not in cards


def experts(data, lang="en"):
    at = AppTest.from_function(
        experts_script, kwargs={"dash": str(DASH), "data": data, "lang": lang}
    )
    at.run(timeout=30)
    assert not at.exception, at.exception
    return at.dataframe[0].value, at


def test_experts_page_keeps_every_value_and_says_what_the_public_sees(data):
    table, at = experts(data)
    day1 = table[table["target_date"] == ISSUE + pd.Timedelta(days=1)].set_index("name")
    # the stale city's model numbers are all still here, for analysis
    assert day1.loc["Faisalabad", "combined"] == f"{VALUE['FSD'] + 1:.0f}"
    assert day1.loc["Faisalabad", "lightgbm"] == f"{VALUE['FSD'] + 2:.0f}"
    assert day1.loc["Faisalabad", "fc_public"] == "Withheld"
    assert day1.loc["Faisalabad", "fc_truth_age"] == "16"
    assert day1.loc["Peshawar", "fc_truth_age"] == "–"  # not recorded: a dash, not "None"
    assert day1.loc["Larkana", "fc_input"] == "Inputs unavailable"
    assert day1.loc["Islamabad", "fc_public"] == "Shown"
    assert day1.loc["Rawalpindi", "fc_public"] == "Shown with a warning"
    assert day1.loc["Peshawar", "fc_input"] == "Not recorded (older forecast)"
    assert any("withholds our forecast" in c.value for c in at.caption)


def test_pages_agree_city_by_city(data):
    """What the experts' table says the public sees is what the city page shows."""
    table, _ = experts(data)
    public = table.drop_duplicates("name").set_index("name")["fc_public"]
    names = {"ISB": "Islamabad", "RWP": "Rawalpindi", "KHI": "Karachi", "QUE": "Quetta",
             "FSD": "Faisalabad", "LRK": "Larkana", "PEW": "Peshawar"}  # fmt: skip
    for code, name in names.items():
        cards, _, at = run_city(data, code)
        shown = f"<b>{VALUE[code] + 1:.0f}</b>" in cards
        assert shown == (public[name] != "Withheld"), code
        warned = public[name] in ("Shown with a warning", "Withheld")
        assert bool(at.warning) == warned, code


def test_experts_page_without_provenance_columns(tmp_path):
    old = forecasts().drop(columns=list(fr.PROVENANCE))
    path = tmp_path / "old.parquet"
    old.to_parquet(path, index=False)
    table, _ = experts(str(path))
    assert set(table["fc_input"].dropna()) == {"Not recorded (older forecast)"}
    assert set(table["fc_public"].dropna()) == {"Shown, input freshness not recorded"}
