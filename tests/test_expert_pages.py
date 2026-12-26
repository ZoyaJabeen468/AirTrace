"""The experts' pages in the dark design: every number of the old pages is still there, small
samples say so, and air level colours stay for air levels."""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("streamlit")
DASH = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASH))

import expert as ex  # noqa: E402
import i18n  # noqa: E402
import nav  # noqa: E402
import style  # noqa: E402
import theme_expert  # noqa: E402
import theme_today  # noqa: E402

CITIES = pd.DataFrame(
    {"city_code": ["LHE", "KHI", "UET"], "city_name": ["Lahore", "Karachi", "Quetta"],
     "city_name_ur": ["لاہور", "کراچی", "کوئٹہ"]}
)  # fmt: skip


def page_script(page, dash, data, lang):
    import importlib
    import io
    import sys

    sys.path.insert(0, dash)
    import pandas as pd
    import streamlit as st

    st.session_state["lang"] = lang
    mod = importlib.import_module(f"views.{page}")
    tables = {k: pd.read_json(io.StringIO(v), orient="split") for k, v in data.items()}
    mod.table = lambda name: tables[name].copy()
    if hasattr(mod, "has"):
        mod.has = lambda name: name in tables
    if "source_reliability" in tables:
        r = tables["source_reliability"]
        r["month"] = pd.to_datetime(r["month"]).dt.tz_localize(None)
    if hasattr(mod, "city_status"):
        status = tables["city_status"].set_index("city_code")
        for c in ("last_sensor_reading_utc",):
            status[c] = pd.to_datetime(status[c], utc=True)
        mod.city_status = lambda: status
    mod.page_top("**now**")
    mod.render()


def render(page, tables, lang="en"):
    from streamlit.testing.v1 import AppTest

    data = {k: v.to_json(orient="split", date_format="iso") for k, v in tables.items()}
    kw = {"page": page, "dash": str(DASH), "data": data, "lang": lang}
    at = AppTest.from_function(page_script, kwargs=kw).run(timeout=60)
    assert not at.exception, at.exception
    return at


def page_html(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def words(at) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page_html(at))).split())


# ---------------------------------------------------------------- data


def skill_rows(fset="backtest", evidence=None) -> pd.DataFrame:
    shapes = {
        "LHE": (13.7, 8.8, 18.0, "better_than_persistence", 415),
        "KHI": (-1.0, -38.9, 23.3, "no_clear_difference", 85),
        "UET": (-17.6, None, None, "insufficient", 29),
    }
    out = []
    for lead in (1, 2):
        for code, (v, lo, hi, ev, n) in shapes.items():
            out.append(
                {"forecast_set": fset, "city_code": code, "model": "combined", "lead_day": lead,
                 "view": "latest", "mae": 11.0, "persistence_mae": 12.0, "forecasts": n,
                 "skill_vs_persistence_pct": v, "skill_range_low": lo, "skill_range_high": hi,
                 "evidence": evidence or ev, "bias": 0.4, "months": 12, "weeks": 52,
                 "first_date": "2025-12-01", "last_date": "2026-12-01"}
            )  # fmt: skip
    return pd.DataFrame(out)


def score_rows(fset="backtest") -> pd.DataFrame:
    rows = [("combined", 11.3, 10.6, 12.6), ("persistence", 13.9, 0.0, None)]
    return pd.DataFrame(
        [
            {"forecast_set": fset, "city_code": "ALL", "season": "All year", "model": m,
             "lead_day": lead, "mae": mae, "rmse": 18.0, "forecasts": 4662,
             "skill_vs_persistence_pct": skill, "persistence_mae": same_days}
            for lead in (1, 2)
            for m, mae, skill, same_days in rows
        ]
    )  # fmt: skip


def quality_rows() -> pd.DataFrame:
    row = {
        "forecast_set": "live", "period": "all", "view": "latest", "model": "combined",
        "lead_day": 0, "forecasts": 61, "cities": 7, "weeks": 1, "mae": 19.4,
        "persistence_mae": 26.5, "bias": -1.3, "skill_vs_persistence_pct": 26.7,
        "skill_range_low": None, "skill_range_high": None, "evidence": "insufficient",
    }  # fmt: skip
    groups = (("all", "all"), ("display_state", "complete"))
    return pd.DataFrame([row | {"grouping": g, "group": name} for g, name in groups])


def forecast_tables(fset="backtest", evidence=None) -> dict:
    return {
        "cities": CITIES, "forecast_scorecard": score_rows(fset),
        "forecast_city_skill": skill_rows(fset, evidence), "forecast_quality": quality_rows(),
    }  # fmt: skip


# ---------------------------------------------------------------- shared parts


def test_every_new_text_has_both_languages_and_the_same_fields():
    new = {k: v for k, v in i18n.STR.items() if k.startswith("ex_")}
    assert len(new) > 50
    for k, (en, urdu) in new.items():
        assert en.strip() and urdu.strip(), k
        fields = [set(re.findall(r"{(\w+)}", x)) for x in (en, urdu)]
        assert fields[0] == fields[1], k


def test_every_style_variable_is_defined_and_no_air_level_colour_is_borrowed():
    css = theme_expert.CSS_EXPERT + theme_expert.CSS_EXPERT_UR
    defined = set(re.findall(r"(--[\w-]+)\s*:", css + theme_today.CSS_TODAY))
    missing = set(re.findall(r"var\((--[\w-]+)", css)) - defined
    assert not missing, missing
    # evidence, bars and marks must not look like an air level
    used = {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}", css)}
    assert not used & {c.lower() for c in style.DARK_COLORS}


@pytest.mark.parametrize("values", [[5, 9], [-60, -10], [-39, 24], [0], [None, float("nan")]])
def test_zero_is_always_on_the_line_and_nothing_leaves_it(values):
    axis = ex.Axis(values, "%")
    assert 0 in axis.ticks and len(axis.ticks) <= 6
    assert 0 <= axis.at(0) <= 100
    for v in values:
        if v is not None and v == v:
            assert 0 <= axis.at(v) <= 100


def test_a_range_is_drawn_only_when_there_is_one():
    axis = ex.Axis([-20, 20])
    assert "<u" in axis.dot(5, 1, 9, "b") and "<u" not in axis.dot(5, float("nan"), 9.0, "f")


def test_numbers_keep_their_sign(monkeypatch):
    assert ex.signed(4.25, unit="%") == "+4.2%" and ex.signed(-4) == "−4.0"
    assert ex.signed(-0.04) == "0.0"  # never "-0.0"
    assert ex.span(-3.0, 8.0) == "−3.0 to +8.0"
    monkeypatch.setattr(ex, "ltr", lambda s: f"\u2066{s}\u2069")
    # in Urdu the percent sign stays inside the left-to-right part, or it jumps to the other side
    assert ex.signed(4.2, unit="%") == "\u2066+4.2%\u2069"


def test_on_phones_every_value_says_its_heading():
    out = ex.grid([("City", ""), ("Miss", "big"), ("RMSE", "n")], [["Lahore", "11", "18"]])
    assert "data-k='RMSE'>18" in out and "scope='row'>Lahore" in out


# ---------------------------------------------------------------- forecast accuracy


def test_cities_stand_under_what_past_tests_showed():
    at = render("forecasts", forecast_tables())
    seen = words(at)
    places = [seen.index(w) for w in ("Clearly better 1 city", "No clear difference 1 city",
                                      "Too little data 1 city")]  # fmt: skip
    assert places == sorted(places)
    assert places[0] < seen.index("Lahore") < places[1] < seen.index("Karachi") < places[2]
    assert "+13.7%" in seen and "+8.8 to +18.0" in seen and "−38.9 to +23.3" in seen
    assert "Not worked out" in seen  # no range for the small sample


def test_the_key_figure_compares_the_same_days():
    """Repeating is measured on all days, our forecast only where it exists: 13.9 here would be
    an unfair comparison, 12.6 is the one on the same days."""
    seen = words(render("forecasts", forecast_tables()))
    assert "on the same days: 12.6" in seen and "on the same days: 13.9" not in seen
    assert "1 of 3" in seen


@pytest.mark.parametrize(("lang", "said"), [("en", "Too few forecasts to judge yet"),
                                            ("ur", "پیش گوئیاں ابھی بہت کم")])  # fmt: skip
def test_real_forecasts_never_look_like_a_result_while_few(lang, said):
    from streamlit.testing.v1 import AppTest

    data = {
        k: v.to_json(orient="split") for k, v in forecast_tables("live", "insufficient").items()
    }
    kw = {"page": "forecasts", "dash": str(DASH), "data": data, "lang": lang}
    at = AppTest.from_function(page_script, kwargs=kw)
    at.session_state["fc_set"] = "live"
    at.run(timeout=60)
    assert not at.exception, at.exception
    assert said in words(at)
    assert any(w.value == i18n.STR["cs_note_live"][lang == "ur"] for w in at.warning)
    assert "ex-mk b'" not in page_html(at)  # nothing is marked as clearly better


def live_tables(day1=(47, 2, "insufficient"), both=(87, 2, "insufficient"), cities=None) -> dict:
    """Real forecasts: (forecasts, weeks, result) for the next day and for both days together."""
    base = quality_rows().iloc[0].to_dict()
    rows = []
    for period in ("all", "prospective"):
        for lead, (n, weeks, found) in {1: day1, 2: (40, 2, "insufficient"), 0: both}.items():
            rows.append(base | {"period": period, "lead_day": lead, "forecasts": n - 5 * (
                period == "prospective"), "weeks": weeks, "evidence": found})  # fmt: skip
    score = score_rows("live").assign(forecasts=day1[0])
    skill = skill_rows("live", None if cities else "insufficient")
    return forecast_tables("live") | {
        "forecast_quality": pd.concat([pd.DataFrame(rows), quality_rows().iloc[1:]]),
        "forecast_scorecard": score,
        "forecast_city_skill": skill,
    }  # fmt: skip


def live_page(tables: dict, lang: str = "en"):
    from streamlit.testing.v1 import AppTest

    data = {k: v.to_json(orient="split") for k, v in tables.items()}
    kw = {"page": "forecasts", "dash": str(DASH), "data": data, "lang": lang}
    at = AppTest.from_function(page_script, kwargs=kw)
    at.session_state["fc_set"] = "live"
    at.run(timeout=60)
    assert not at.exception, at.exception
    return at


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_band_says_how_many_real_forecasts_are_still_needed(lang):
    at = live_page(live_tables(), lang)
    page = page_html(at)
    band = page.split("class='ex-need'")[1].split("</dl>")[0]
    assert i18n.STR["ex_need_title"][lang == "ur"] in band
    assert "<dd>47<small>" in band and "<dd>2<small>" in band
    assert "50" in band and "4" in band
    assert "width:94.0%" in band and "width:50.0%" in band  # 47 of 50, 2 of 4
    # it stands above the first figure
    assert page.index("class='ex-need'") < page.index("ex-kpi")


def test_the_band_belongs_to_the_real_forecasts_only():
    assert "class='ex-need'" not in page_html(render("forecasts", forecast_tables()))


def test_each_day_is_judged_on_its_own():
    """Both days together pass 50 forecasts and 4 weeks before the next day alone does. The
    warning beside the next day's percentage must not go away then."""
    at = live_page(live_tables((44, 4, "insufficient"), (86, 4, "no_clear_difference")))
    assert "class='ex-need'" in page_html(at)
    assert words(at).count("Too few forecasts to judge yet") >= 1


def test_the_warning_goes_away_when_there_are_enough():
    enough = (61, 5, "no_clear_difference")
    at = live_page(live_tables(enough, (120, 5, "no_clear_difference"), cities=True))
    seen = words(at)
    assert "class='ex-need'" not in page_html(at)
    assert "Too few forecasts to judge yet" not in seen
    # a city that can be judged is counted, instead of "too few to judge any city"
    assert not [w for w in at.warning if w.value == i18n.STR["cs_note_live"][0]]
    assert "Better than persistence in **1 of 3** cities" in seen


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_test_period_stands_on_its_own(lang):
    at = live_page(live_tables(), lang)
    page = page_html(at)
    after = page.split("class='ex-since'")[1]
    assert i18n.STR["ex_since_title"][lang == "ur"] in after
    assert "<dd>82</dd>" in after  # its own 82 forecasts, not the 87 since the start
    assert i18n.STR["ex_since_text"][lang == "ur"] in after


# ---------------------------------------------------------------- which data to trust


def trust_tables() -> dict:
    status = pd.DataFrame(
        {"city_code": ["LHE", "KHI", "UET"], "coverage_7d": ["sensor", "mixed", "estimated"],
         "measured_share_7d": [0.99, 0.4, 0.0], "calibrated_share_7d": [0.6, 0.0, 0.0],
         "sensors_reporting_24h": [31, 1, 0], "sensors_active_7d": [32, 2, 0],
         "last_sensor_reading_utc": ["2026-12-24T08:00:00Z", "2026-12-23T08:00:00Z", None]}
    )  # fmt: skip
    rel = pd.DataFrame(
        [{"city_code": c, "source_type": s, "month": m, "reliability_score": v, "mean_bias_pm25": b}
         for c, s, m, v, b in (
            ("LHE", "low_cost", "2026-12", 81, 0.0), ("LHE", "model", "2026-12", 78, -40.9),
            ("KHI", "low_cost", "2026-12", 85, 0.0), ("KHI", "model", "2026-12", 72, 2.1),
            ("LHE", "reference", "2026-02", 76, 0.0))]
    )  # fmt: skip
    rel["month"] = pd.to_datetime(rel["month"])
    return {"cities": CITIES, "city_status": status, "source_reliability": rel}


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_coverage_scores_and_bias(lang):
    at = render("reliability", trust_tables(), lang)
    page, seen = page_html(at), words(at)
    for mark in ("td-mk m", "td-mk x", "td-mk e"):  # the site's own source signs
        assert mark in page or mark.replace("td-mk ", "") in page
    for number in ("99%", "40%", "76 / 100", "−40.9", "+2.1"):
        assert number in seen
    assert "class='lo'" in page and "class='hi'" in page
    assert len(at.dataframe) == 2 and len(at.dataframe[0].value) == 3


# ---------------------------------------------------------------- test alerts


def alert_tables() -> dict:
    a = pd.DataFrame(
        {"city_code": ["LHE", "KHI"], "alert_created_at": ["2026-12-12T14:42:00Z"] * 2,
         "kind": ["alert", "all_clear"], "level": [5, 1], "pm25_15min": [226.0, 50.0],
         "latency_s": [3.5, 9.6], "run_id": ["a", "b"], "is_simulated_smog": [True, False],
         "message_en": ["Stay <inside>\nnow\n\nAirTrace", "Better"],
         "message_ur": ["اندر رہیں", "بہتر"]}
    )  # fmt: skip
    return {"cities": CITIES, "alerts_recent": a}


def test_test_alerts_are_marked_and_messages_stay_whole():
    at = render("alerts", alert_tables())
    page = page_html(at)
    assert "not warnings about today" in at.warning[0].value
    assert page.count("<article>") == 2 and page.count("class='sim'") == 1
    assert "Stay &lt;inside&gt;&#10;now&#10;&#10;AirTrace" in page  # escaped, in one block
    assert "9.6 s" in page
    at.toggle[0].set_value(True).run(timeout=60)
    assert "class='sim'" not in page_html(at) and page_html(at).count("<article>") == 1


# ---------------------------------------------------------------- the frame around the pages


def test_all_expert_pages_wear_the_dark_design():
    app = (DASH / "frame.py").read_text(encoding="utf-8")
    for name in ("forecasts", "reliability", "alerts", "open"):
        assert re.search(rf'"{name}": \w+\.page_top', app), name
    assert nav is not None and json.dumps(sorted(ex.EVIDENCE)) == json.dumps(
        sorted(k.removeprefix("fq_ev_") for k in i18n.STR if k.startswith("fq_ev_"))
    )
