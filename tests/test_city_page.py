"""The dark city page: gaps stay gaps, marks say what a number is, a withheld forecast is nowhere,
and nothing of the old page is lost."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("altair")
pytest.importorskip("streamlit")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))

import loader  # noqa: E402
import nav  # noqa: E402
import style  # noqa: E402
import theme_city  # noqa: E402
import theme_today  # noqa: E402
from views import charts, city, notify  # noqa: E402

DAY = pd.Timedelta(days=1)
END = pd.Timestamp("2026-12-23")


def days(values, kinds) -> pd.DataFrame:
    n = len(values)
    return pd.DataFrame(
        {
            "local_date": [END - (n - 1 - i) * DAY for i in range(n)],
            "pm25_best_mean": values, "pm25_provenance": kinds,
            "pm25_mean": [v and v / 2 for v in values],
        }
    )  # fmt: skip


def ahead(*rows) -> pd.DataFrame:
    out = pd.DataFrame(rows, columns=["day", "pm", "lo", "hi", "own"]).assign(cams=71.0)
    return out.astype({"pm": "float64", "lo": "float64", "hi": "float64", "own": "bool"})


def datasets(chart) -> list[list[dict]]:
    return list(chart.to_dict()["datasets"].values())


def past_rows(chart) -> list[dict]:
    return next(d for d in datasets(chart) if "pm25_best_mean" in d[0])


# ---------------------------------------------------------------- charts


def test_a_missing_day_is_a_gap_and_marks_say_what_a_day_is():
    d = days([40.0, 60.0, 130.0, 240.0], ["measured", "mixed", "estimated", "calibrated"])
    d = d[d["local_date"] != END - 2 * DAY]  # the 21st is not in the data at all
    c = charts.pm_timeline(d, END - 3 * DAY, END, ahead(), phone=False)
    rows = past_rows(c)
    assert [r["pm25_best_mean"] for r in rows] == [40.0, None, 130.0, 240.0]
    assert [r["at"] for r in rows] == [0, 1, 2, 3]  # its place on the axis stays empty
    lines = [x["mark"] for x in c.to_dict()["layer"] if x["mark"]["type"] == "line"]
    assert len(lines) == 2 and all(m["invalid"] is None for m in lines)  # never bridged
    ground = style.DARK["ground"]
    # sensors filled with the level's colour, an estimate empty with that colour around it
    assert rows[0]["f"] == rows[0]["c"] == style.DARK_COLORS[2]
    assert rows[2]["f"] == ground and rows[2]["c"] == style.DARK_COLORS[4]
    assert rows[3]["f"] == style.DARK_COLORS[5]


def test_the_days_ahead_stand_apart_and_only_our_prediction_gets_a_diamond():
    d = days([100.0] * 30, ["measured"] * 30)
    a = ahead((END + DAY, 185.0, 128.0, 232.0, True), (END + 2 * DAY, 71.0, None, None, False))
    c = charts.pm_timeline(d, END - 29 * DAY, END, a, phone=False)
    zone = next(x for x in datasets(c) if "u" in x[0])[0]
    rows = next(x for x in datasets(c) if "own" in x[0])
    assert zone["a"] > 29 and all(zone["a"] < r["at"] < zone["b"] for r in rows)
    # pointing at a coming day names that day, never the last measured one
    tips = next(x for x in datasets(c) if "range" in x[0])
    assert len(tips) == 32 and [r["at"] for r in tips[-2:]] == [r["at"] for r in rows]
    assert tips[-2]["said"] == "24 Dec 2026" and tips[-2]["range"] == "128–232"
    assert "not a measurement" in tips[-2]["kind"] and "uncorrected" in tips[-1]["kind"]
    assert rows[1]["c"] == style.DARK["ink-2"]  # uncorrected estimate: no air level colour
    marks = [
        (x["mark"].get("shape"), x["transform"][0]["filter"])
        for x in c.to_dict()["layer"]
        if x["mark"]["type"] in ("point", "circle") and "own" in str(x.get("transform"))
    ]
    assert marks == [("diamond", "datum.own"), (None, "!datum.own")]
    axis = c.to_dict()["layer"][-1]["encoding"]["x"]["axis"]
    assert "24 Dec" in axis["labelExpr"] and "25 Dec" in axis["labelExpr"]


@pytest.mark.parametrize("n", [30, 90, 180, 365, 730])
@pytest.mark.parametrize("phone", [False, True])
def test_every_period_draws_with_few_enough_dates(n, phone):
    a = ahead((END + DAY, 90.0, None, None, True))
    c = charts.pm_timeline(days([50.0] * n, ["measured"] * n), END - (n - 1) * DAY, END, a, phone)
    axis = next(x["encoding"]["x"]["axis"] for x in c.to_dict()["layer"]
                if (x["encoding"].get("x") or {}).get("axis"))  # fmt: skip
    assert len(axis["values"]) <= (4 if phone else 9)
    assert len(past_rows(c)) == n


def hours() -> pd.DataFrame:
    rows = [(END, 21, 100.0, "measured"), (END, 22, 150.0, "calibrated"),
            (END + DAY, 0, 240.0, "estimated"), (END + DAY, 1, np.nan, "unavailable")]  # fmt: skip
    return pd.DataFrame(rows, columns=["local_date", "local_hour", "pm25", "pm25_provenance"])


def test_hour_bars_are_filled_only_when_sensors_reported():
    rows = next(d for d in datasets(charts.hour_bars(hours(), False)) if "pm" in d[0])
    assert [r["pm"] for r in rows] == [100.0, 150.0, None, 240.0, None]  # 23:00 is missing: a gap
    ground = style.DARK["ground"]
    assert rows[0]["f"] == rows[0]["c"] and rows[1]["f"] == rows[1]["c"]
    assert rows[3]["f"] == ground and rows[3]["c"] == style.DARK_COLORS[5]


def test_newest_hours_come_as_they_are():
    h = hours().assign(city_code="LHE")
    out = loader.newest_hours(h, 3)  # 23:00, 00:00, 01:00
    assert list(out["local_hour"]) == [0, 1] and out["pm25"].isna().tolist() == [False, True]
    old = loader.newest_hours(h.drop(columns="pm25_provenance"), 40)
    assert set(old["pm25_provenance"]) == {"unavailable"}  # not known, so not called measured


def test_hour_chart_ramp_goes_from_dark_to_bright():
    light = [sum(int(c[i : i + 2], 16) for i in (1, 3, 5)) for c in style.HEAT]
    assert light == sorted(light)
    assert not set(style.HEAT) & set(style.DARK_COLORS)


# ---------------------------------------------------------------- words and styles


def test_who_line(monkeypatch):
    monkeypatch.setattr(city, "t", lambda key, **kw: key + str(kw.get("x", "")))
    monkeypatch.setattr(city, "ltr", str)
    said = [city.who_line(v) for v in (None, 8.0, 15.0, 20.0, 186.0)]
    assert said == ["", "cy_who_under", "cy_who_under", "cy_who_over", "cy_who12"]


def test_every_style_variable_is_defined():
    import re

    css = theme_today.CSS_TODAY + theme_city.CSS_CITY + theme_city.CSS_CITY_UR
    used = set(re.findall(r"var\(--([\w-]+)", css))
    assert used <= {"c", *re.findall(r"--([\w-]+)\s*:", css)}  # --c: set on each mark
    assert css.count("{") == css.count("}")


# ---------------------------------------------------------------- the whole page


def _render(monkeypatch, code, lang="en", phone=False):
    from streamlit.testing.v1 import AppTest

    now = pd.Timestamp(notify.today_pkt())
    span = pd.date_range(now - 40 * DAY, now - DAY)
    kind = {"LHE": "calibrated", "FSD": "measured", "KSR": "estimated", "LRK": "mixed"}
    daily = pd.DataFrame(
        [
            {
                "city_code": c, "local_date": d, "pm25_best_mean": 111.0 + 11 * i,
                "pm25_mean": 91.0, "hours_with_pm25": 24, "completeness": 1.0,
                "pm25_provenance": kind[c], "sensors_reporting": 5.0,
                "pm25_best_source": "cams_city" if c == "KSR" else "sensors",
                "sensor_check": "sensors_disagree" if c == "FSD" else "corroborated",
                "hours_ground": {"KSR": 0, "LRK": 13}.get(c, 24), "hours_sensors_limited": 3,
                "hours_sensors_disagree": 7,
            }
            for i, c in enumerate(kind) for d in span
        ]
    )  # fmt: skip
    cities = pd.DataFrame(
        {
            "city_code": list(kind), "city_name": ["Lahore", "Faisalabad", "Kasur", "Larkana"],
            "city_name_ur": ["لاہور", "فیصل آباد", "قصور", "لاڑکانہ"],
            "province": ["Punjab"] * 3 + ["Sindh"],
        }
    )  # fmt: skip
    fc = [
        {
            "model": m, "city_code": c, "issue_date": now - DAY, "target_date": now + (k - 1) * DAY,
            "lead_day": k, "predicted_pm25": v if m == "combined" else 66.0,
            "input_day_status": st, "truth_age_days": age,
        }
        for c, v, st, age in (("LHE", 144.0, "complete", 0), ("FSD", 777.0, "stale", 18))
        for m in ("combined", "cams") for k in (1, 2)
    ]  # fmt: skip
    fc += [
        {**r, "city_code": "KSR"} for r in fc if r["model"] == "cams" and r["city_code"] == "LHE"
    ]
    source = {"KSR": "corrected_cams"}
    feed = {
        "outlook": [
            {"city_code": c, "day": str((now + n * DAY).date()), "pm25": 140.0 + n, "level": 4,
             "source": source.get(c, "forecast"), "forecast_input_day_status": "complete",
             "forecast_truth_age_days": 0, "multiplier": 1.4}
            for c in ("LHE", "KSR") for n in (0, 1)
        ]
    }  # fmt: skip
    smoke = pd.DataFrame(
        [{"city_code": c, "local_date": now - DAY, "smoke_risk_score": 31.0,
          "smoke_risk_band": "Low", "upwind_fires_48h": 8, "wind_from_deg_48h": 314.0}
         for c in kind]
    )  # fmt: skip
    hour = pd.concat([hours().assign(city_code=c) for c in kind])
    month = pd.DataFrame(
        [{"city_code": c, "month": pd.Timestamp("2026-12-01"), "local_hour": h, "pm25": 50.0 + h}
         for c in kind for h in range(24)]
    )  # fmt: skip
    tables = {"cities": cities, "city_daily": daily, "forecasts_latest": pd.DataFrame(fc)}
    links = []
    for name, value in {
        "table": tables.__getitem__, "has": tables.__contains__, "alerts": lambda: feed,
        "city_status": lambda: None, "smoke_daily": lambda: smoke, "is_phone": lambda: phone,
        "recent_hours": lambda: hour, "hour_by_month": lambda: month,
    }.items():  # fmt: skip
        monkeypatch.setattr(city, name, value)
    monkeypatch.setattr(city.st, "page_link", lambda page, **k: links.append(page))
    for name in ("notify", "health"):
        monkeypatch.setitem(nav.PAGES, name, name)

    def script(code, lang):
        import streamlit as st
        from views import city

        st.session_state["lang"] = lang
        st.session_state.setdefault("city", code)
        city.page_top("Data updated **now**")
        city.render()

    at = AppTest.from_function(script, kwargs={"code": code, "lang": lang}).run(timeout=60)
    assert not at.exception, at.exception
    return at, links


def words(at) -> str:
    return " ".join(x.value for x in [*at.markdown, *at.warning, *at.caption])


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_everything_of_the_old_page_is_still_there(monkeypatch, lang):
    at, links = _render(monkeypatch, "LHE", lang)
    text = words(at).replace("\u2066", "").replace("\u2069", "")
    for value in ("111 <small", "91 µg/m³", "111 µg/m³", "144", "66", "140", "141", "31 / 100"):
        assert value in text, value
    parts = {
        "en": ["What to do", "Limit time outdoors", "7 times", "Hours from sensors",
               "About this number",
               "low-cost sensors corrected", "Based on", "North-west", "Low", "Punjab"],
        "ur": ["کیا کریں", "7 گنا", "سینسر والے گھنٹے", "بنیاد", "شمال مغرب", "پنجاب"],
    }[lang]  # fmt: skip
    for word in parts:
        assert word in text, word
    assert sorted(links) == ["health", "notify"]
    assert len(at.selectbox[0].options) == 4
    assert len(at.get("vega_lite_chart") or at.get("arrow_vega_lite_chart")) == 3


def test_a_withheld_forecast_is_neither_in_the_cards_nor_in_the_chart(monkeypatch):
    seen = {}
    real = city.pm_timeline
    monkeypatch.setattr(
        city, "pm_timeline", lambda d, a, b, ahead, phone: (seen.update(a=ahead),
                                                            real(d, a, b, ahead, phone))[1]
    )  # fmt: skip
    at, _ = _render(monkeypatch, "FSD")
    text = words(at)
    assert "777" not in text and "temporarily withheld" in text
    assert list(seen["a"]["pm"]) == [66.0, 66.0] and not seen["a"]["own"].any()
    assert "Sensors disagree" in text and len(at.warning) == 2  # the sensors, the forecast


@pytest.mark.parametrize(("code", "mark", "said"),
                         [("KSR", "td-mk e", "This is not a measurement"),
                          ("LRK", "td-mk m", "sensors covered only 13 of 24 hours")])  # fmt: skip
def test_estimates_say_so_right_under_the_number(monkeypatch, code, mark, said):
    at, _ = _render(monkeypatch, code)
    now = next(m.value for m in at.markdown if "cy-now" in m.value)
    assert mark in now
    assert said in at.warning[0].value


def test_on_a_phone_the_forecast_comes_before_the_details(monkeypatch):
    for phone, order in ((True, ["next", "past", "about"]), (False, ["about", "past", "next"])):
        text = words(_render(monkeypatch, "LHE", phone=phone)[0])
        at = {"next": text.index("Forecast for the next days"), "about": text.index("cy-about"),
              "past": text.index("Past days, then")}  # fmt: skip
        assert sorted(at, key=at.get) == order


def test_choosing_another_city_and_period(monkeypatch):
    at, _ = _render(monkeypatch, "LHE")
    at.selectbox[0].select("KSR").run(timeout=60)
    assert not at.exception and at.session_state["city"] == "KSR"
    assert "This is not a measurement" in words(at)


def test_the_city_list_can_be_pressed():
    """Streamlit's empty toolbar lies over the title row on wide screens: found on 24 Dec 2026, it
    caught every press on the city list."""
    assert '[data-testid="stToolbar"] {pointer-events: none;}' in theme_city.CSS_CITY
