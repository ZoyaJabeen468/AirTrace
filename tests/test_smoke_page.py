"""The Smoke from fires page in the dark design: every fire and city is still there with the same
numbers, and the page never claims more than the score can say."""

from __future__ import annotations

import base64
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

import i18n  # noqa: E402
import style  # noqa: E402

DAY = pd.Timestamp("2026-12-23")
# code -> (risk score, band, fires in the wind's path, all fires, wind from, pm, kind of number)
CITIES = {
    "FSD": (77.2, "Elevated", 99, 310, 332.9, 150.4, "calibrated"),
    "LHE": (31.0, "Low", 8, 247, 337.3, 186.0, "calibrated"),
    "KSR": (45.6, "Low", 13, 234, 340.5, 285.7, "estimated"),
    "SKZ": (42.0, "Low", 9, 131, 10.0, 93.0, "mixed"),
    "ABT": (0.0, "None", 0, 149, 64.0, 50.4, "measured"),
}


def tables(cities=None) -> dict[str, pd.DataFrame]:
    cities = cities or CITIES
    codes = list(cities)
    smoke, daily = [], []
    for code, (score, name, near, every, wind, pm, kind) in cities.items():
        # days before, a hole on 10 December, and the unfinished day that must not be used
        for back in range(-1, 130):
            day = DAY - pd.Timedelta(days=back)
            if day == pd.Timestamp("2026-12-10"):
                continue
            now = back == 0
            smoke.append((code, day.date().isoformat(), score if now else 99.0,
                          name if now else "Very high", near if now else 777, every, wind,
                          pm if now else 400.0))  # fmt: skip
            daily.append((code, day.date().isoformat(), 5 if back < 0 else 24,
                          pm if now else 400.0, kind))  # fmt: skip
    fires = pd.DataFrame(
        {"acq_ts_utc": ["2026-12-20T09:00:00Z", "2026-12-21T21:30:00Z", "2026-12-22T09:10:00Z"],
         "lat": [30.1, 31.2, 28.4], "lon": [71.0, 73.1, 69.9], "frp_mw": [400.0, 900.0, 1700.0],
         "confidence": ["low", "nominal", "high"]}
    )  # fmt: skip
    rel = [("ALL", 64.4, 161.7, 0.1)]
    rel += [(f"C{i}", 60.0, 150.0, -0.02 if i == 0 else 0.05) for i in range(20)]
    past = pd.DataFrame(
        rel,
        columns=["city_code", "next_pm25_no_smoke", "next_pm25_high_very_high",
                 "corr_load_beyond_today"],
    )  # fmt: skip
    return {
        "cities": pd.DataFrame(
            {"city_code": codes, "city_name": [f"City {c}" for c in codes],
             "city_name_ur": [f"شہر {c}" for c in codes],
             "lat": [30.0 + i for i in range(len(codes))],
             "lon": [70.0 + i for i in range(len(codes))]}
        ),
        "city_daily": pd.DataFrame(
            daily, columns=["city_code", "local_date", "hours_with_pm25", "pm25_best_mean",
                            "pm25_provenance"]),
        "smoke": pd.DataFrame(
            smoke, columns=["city_code", "local_date", "smoke_risk_score", "smoke_risk_band",
                            "upwind_fires_48h", "fires_last_48h", "wind_from_deg_48h",
                            "pm25_best_mean"]),
        "fires_recent": fires,
        "smoke_vs_pm25": past.assign(season="Oct-Nov (rice stubble)"),
    }  # fmt: skip


def page_script(dash, data, lang):
    import io
    import sys

    sys.path.insert(0, dash)
    import pandas as pd
    import streamlit as st
    from views import fires

    st.session_state.setdefault("lang", lang)
    got = {k: pd.read_json(io.StringIO(v), orient="split") for k, v in data.items()}
    for k in ("city_daily", "smoke"):
        got[k]["local_date"] = pd.to_datetime(got[k]["local_date"])
    fires.table = lambda name: got[name].copy()
    fires.smoke_daily = lambda: got["smoke"].copy()
    fires.has = lambda name: name in got
    fires.page_top("**now**")
    fires.render()


def open_page(lang="en", data=None, **state):
    from streamlit.testing.v1 import AppTest

    data = {k: v.to_json(orient="split") for k, v in (data or tables()).items()}
    kw = {"dash": str(DASH), "data": data, "lang": lang}
    at = AppTest.from_function(page_script, kwargs=kw)
    for k, v in state.items():
        at.session_state[k] = v
    return ok(at.run(timeout=60))


def ok(at):
    assert not at.exception, at.exception
    return at


def page_html(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def words(text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def rows(page: str) -> dict[str, str]:
    found = re.findall(r"<tr><th scope='row'>(.*?)</th>(.*?)</tr>", page)
    return {name: cells for name, cells in found}


def test_every_city_is_listed_with_its_own_numbers_worst_first():
    page = page_html(open_page())
    shown = rows(page)
    order = sorted(CITIES, key=lambda c: -CITIES[c][0])
    assert list(shown) == [f"City {c}" for c in order]
    sign = {"measured": "s", "calibrated": "s", "mixed": "m", "estimated": "e"}
    for code, (score, _, near, every, wind, pm, kind) in CITIES.items():
        cells = shown[f"City {code}"]
        assert f"<b>{score:.0f}</b><span class='sm-meter'" in cells
        assert f"width:{score:.0f}%" in cells
        assert f"<b>{near}</b>" in cells and f">{every}</td>" in cells
        assert f"rotate({wind:.0f}deg)" in cells
        assert f"<b>{pm:.0f}</b><i class='td-mk {sign[kind]}'" in cells
        assert style.CATEGORIES[style.level(pm)][0] in cells
    assert [words(x) for x in re.findall(r"<h3>(Risk.*?)</h3>", page)] == [
        "Risk: elevated", "Risk: low", "Risk: none",
    ]  # fmt: skip


def test_the_sign_of_a_source_stands_only_beside_the_number_it_belongs_to():
    data = tables()
    data["smoke"].loc[data["smoke"]["city_code"] == "LHE", "pm25_best_mean"] = 120.0
    shown = rows(page_html(open_page(data=data)))
    assert "<b>120</b><span" in shown["City LHE"]  # another number than the site's: no sign
    assert "<b>150</b><i class='td-mk s'" in shown["City FSD"]


def test_key_figures_count_the_fires():
    seen = words(page_html(open_page()))
    assert "Fires seen 3 last 14 days" in seen and "Almost certainly fires 1 " in seen
    assert "Total heat of the fires 3 GW" in seen


def test_the_panel_follows_the_chosen_city_and_so_does_the_history():
    at = open_page(fire_city="KSR")
    panel = next(m.value for m in at.markdown if "class='sm-now'" in m.value)
    assert "<b>46</b><span>Low</span>" in panel and "<b>286</b><i class='td-mk e'" in panel
    assert [s.value for s in at.selectbox] == ["KSR", "KSR"]
    ok(at.selectbox[1].select("ABT").run())
    assert [s.value for s in at.selectbox] == ["ABT", "ABT"]
    panel = next(m.value for m in at.markdown if "class='sm-now'" in m.value)
    assert "<b>0</b><span>None</span>" in panel


def test_the_map_keeps_each_fire_with_time_heat_and_certainty_and_names_every_city():
    from views import fires as page

    at = open_page()
    spec = json.loads(at.get("deck_gl_json_chart")[0].proto.json)
    layers = {x["id"]: x for x in spec["layers"]}
    tips = [f"{d['name']} {d['line1']} {d['line2']}" for d in layers["fires"]["data"]]
    assert len(tips) == 3 and layers["fires"]["pickable"]
    assert "20 Dec 14:00" in tips[0] and "400 MW · less certain" in tips[0]
    assert "almost certain" in tips[2]
    # a tag inside the data would be shown as text: only the box around it is HTML
    assert not any("<" in tip for tip in tips)
    lahore = next(d for d in layers["cities"]["data"] if d["city_code"] == "LHE")
    assert (lahore["name"], lahore["line2"]) == ("City LHE", "Low")
    assert lahore["line1"] == "Smoke risk (0 to 100): 31"
    assert {d["city_code"] for d in layers["cities"]["data"]} == set(CITIES)
    assert [d["city_code"] for d in layers["chosen"]["data"]] == ["LHE"]
    assert page.SEASON  # the page module is the one that was drawn


def test_the_arrow_comes_from_where_the_wind_comes_and_circles_carry_the_score():
    from views import smoke_map

    def drawing(icon: dict) -> str:
        return base64.b64decode(icon["url"].split(",", 1)[1]).decode()

    assert "rotate(337 " in drawing(smoke_map.wind_arrow(337.3))
    assert ">31</text>" in drawing(smoke_map.pin("31", False))
    # small rings on phones; the chosen city keeps its number
    assert "<text" not in drawing(smoke_map.pin("31", False, small=True))
    assert ">31</text>" in drawing(smoke_map.pin("31", True, small=True))


def test_the_history_ends_with_the_newest_full_day_and_shows_holes():
    from views import charts

    data = tables()["smoke"]
    h = data[(data["city_code"] == "LHE") & (data["local_date"] <= "2026-12-23")]
    made = charts.smoke_bars(h, DAY - pd.Timedelta(days=119), DAY, phone=False).to_dict()
    bars = next(v for v in made["datasets"].values() if v and "score" in v[0])
    assert len(bars) == 120 and bars[-1]["score"] == 31.0
    assert [b["risk"] for b in bars].count("–") == 1  # 10 December has no score and no bar
    assert next(b for b in bars if b["risk"] == "–")["score"] is None


def test_the_limits_are_said_in_full_with_the_numbers_of_the_data():
    page = page_html(open_page())
    seen = words(page)
    said = i18n.STR["limits_text"][0].format(low="64", high="162", beyond="0.05", pos=19, n=20)
    for para in said.split("\n\n"):
        name, text = re.match(r"\*\*(.+?)\*\*\s*(.+)", para, re.S).groups()
        text = text.replace("**", "")
        assert name.rstrip(".:") in seen
        assert text[1:40] in seen.replace(" ,", ",").replace(" .", ".")
    assert "not proof that fires caused the smog" in seen
    assert page.count("<i class='y'></i>") == 19 and "19 of 20 cities" in seen


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_wording_is_there_in_both_languages(lang):
    i = int(lang == "ur")
    at = open_page(lang)
    seen = words(page_html(at))
    for key in ("page_fires", "fr_intro", "fires_title", "fires_caption", "detections", "high_conf",
                "fire_power", "fr_period", "fr_high_note", "attr_title", "attr_caption",
                "score_0_100", "upwind_fires", "all_fires", "wind_from", "pm25", "fr_history",
                "fr_history_sub", "limits_title", "td_kind_s", "kind_mixed", "kind_estimated",
                "sm_no_smoke", "sm_smoky", "sm_avg_note"):  # fmt: skip
        assert i18n.STR[key][i] in seen, key
    assert [s.label for s in at.selectbox] == [
        i18n.STR["city"][i], i18n.STR["city_history"][i],
    ]  # fmt: skip
    assert at.expander[0].label == i18n.STR["ov_table"][i]  # the table that can be sorted
    assert len(at.dataframe[0].value) == len(CITIES)


def test_no_smoke_data_for_the_day_is_said():
    data = tables()
    data["smoke"] = data["smoke"][data["smoke"]["local_date"] < "2026-12-20"]
    at = open_page(data=data)
    assert "No data" in words(page_html(at)) and not rows(page_html(at))


def test_fire_colour_is_no_air_level_and_the_page_is_dark():
    assert style.FIRE not in style.DARK_COLORS
    assert '"fires": fires.page_top' in (DASH / "frame.py").read_text(encoding="utf-8")
