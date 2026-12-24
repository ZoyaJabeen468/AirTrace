"""The dark Today page: readable colours, marks that keep measured, estimated and predicted apart,
and no number that the display rules withhold."""

from __future__ import annotations

import base64
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("altair")
pytest.importorskip("streamlit")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))

import forecast_rules as fr  # noqa: E402
import nav  # noqa: E402
import style  # noqa: E402
import theme_today  # noqa: E402
from views import notify, overview, today_map  # noqa: E402

D = style.DARK


def _linear(colour: str) -> list[float]:
    parts = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]


def contrast(a: str, b: str) -> float:
    lum = [sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), _linear(x), strict=True))
           for x in (a, b)]  # fmt: skip
    return (max(lum) + 0.05) / (min(lum) + 0.05)


# colour-blind simulation (Machado et al. 2009, full strength) on linear RGB
SEEN_BY = {
    "normal": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216),
               (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413),
               (-0.011820, 0.042940, 0.968881)),
}  # fmt: skip


def _oklab(colour: str, eye: str) -> tuple[float, float, float]:
    rgb = _linear(colour)
    r, g, b = (
        min(max(sum(m * c for m, c in zip(row, rgb, strict=True)), 0), 1) for row in SEEN_BY[eye]
    )
    x = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    y = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    z = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (
        0.2104542553 * x + 0.7936177850 * y - 0.0040720468 * z,
        1.9779984951 * x - 2.4285922050 * y + 0.4505937099 * z,
        0.0259040371 * x + 0.7827717662 * y - 0.8086757660 * z,
    )


@pytest.mark.parametrize("ground", ["ground", "surface", "sunk", "navy"])
def test_text_is_readable_on_every_dark_background(ground):
    for text in ("ink", "ink-2", "ink-3", "teal"):
        assert contrast(D[text], D[ground]) >= 4.5, text


def test_the_smog_strip_is_readable():
    for text in ("caution", "ink", "ink-2"):
        assert contrast(D[text], D["caution-ground"]) >= 7


def _gap(a: str, b: str, eye: str) -> float:
    pair = zip(_oklab(a, eye), _oklab(b, eye), strict=True)
    return 100 * sum((x - y) ** 2 for x, y in pair) ** 0.5


@pytest.mark.parametrize("eye", list(SEEN_BY))
def test_the_warning_colour_does_not_look_like_an_air_level(eye):
    for colour in style.DARK_COLORS:
        assert _gap(D["caution"], colour, eye) >= 8, colour


def test_borders_of_controls_can_be_seen():
    assert contrast(D["edge"], D["ground"]) >= 3


def test_air_level_colours_stand_out_and_carry_readable_text():
    assert len(style.DARK_LEVELS) == len(style.CATEGORIES)
    for colour, text in style.DARK_LEVELS:
        for ground in ("ground", "surface", "sunk"):
            assert contrast(colour, D[ground]) >= 3, colour  # WCAG AA for graphics
        assert contrast(colour, text) >= 4.5, colour


@pytest.mark.parametrize(("eye", "least"), [("normal", 12), ("protan", 10), ("deutan", 10)])
def test_air_level_colours_stay_apart(eye, least):
    # the level's name always stands next to the colour as well
    colours = style.DARK_COLORS
    for i, a in enumerate(colours):
        for j, b in enumerate(colours[:i]):
            names = style.CATEGORIES[i][0], style.CATEGORIES[j][0]
            assert _gap(a, b, eye) >= least, names


def test_level_colours_are_not_used_for_the_interface():
    assert not set(style.DARK_COLORS) & set(D.values())
    css = theme_today.CSS_TODAY + theme_today.CSS_TODAY_UR
    assert not [c for c in style.DARK_COLORS if c in css]


def test_every_dark_css_variable_is_defined():
    import re

    css = theme_today.CSS_TODAY + theme_today.CSS_TODAY_UR
    used = set(re.findall(r"var\(--([\w-]+)", css)) - {"c"}  # --c: the colour of one mark
    assert used <= set(re.findall(r"--([\w-]+)\s*:", css))


def _drawing(shape: str) -> str:
    url = today_map.mark(shape, 100.0)["url"]
    return base64.b64decode(url.split(",", 1)[1]).decode()


def test_the_map_draws_each_kind_of_number_differently():
    red = style.DARK_COLORS[3]
    drawn = {s: _drawing(s) for s in "smep"}
    assert len(set(drawn.values())) == 4
    assert f"fill='{red}' stroke='{red}'" in drawn["s"]  # measured: filled
    assert f"fill='{red}'" not in drawn["e"]  # estimate: only an outline
    assert f"fill='{red}'" not in drawn["p"] and "circle" not in drawn["p"]  # prediction: diamond
    assert today_map.NONE in _drawing_none() and red not in _drawing_none()


def _drawing_none() -> str:
    return base64.b64decode(today_map.mark("n", None)["url"].split(",", 1)[1]).decode()


TODAY = pd.DataFrame(
    {
        "city_code": ["LHE", "KSR", "LRK", "SGD", "TUK"],
        "name": ["Lahore", "Kasur", "Larkana", "Sargodha", "Turbat"],
        "province": "x", "lat": 30.0, "lon": 70.0,
        "pm25_best_mean": [186.0, 286.0, 95.0, 60.0, None],
        "pm_txt": ["186", "286", "95", "60", "–"],
        "pm25_provenance": ["calibrated", "estimated", "mixed", "measured", "unavailable"],
        "kind": ["sensor", "estimated", "mixed", "disagree", "unavailable"],
    }
)  # fmt: skip


def test_latest_day_keeps_the_kind_of_every_number():
    p = overview.points(TODAY, pd.DataFrame(), None).set_index("city_code")
    assert dict(p["shape"]) == {"LHE": "s", "KSR": "e", "LRK": "m", "SGD": "s", "TUK": "n"}
    assert list(p["pm"].dropna()) == [186.0, 286.0, 95.0, 60.0]
    assert p.loc["SGD", "warn"] and "disagree" in p.loc["SGD", "what"]  # P0-2b: never hidden


def test_outlook_is_a_prediction_and_says_when_its_inputs_were_old():
    day = date(2026, 12, 25)
    o = fr.with_alert_states(
        pd.DataFrame(
            {
                "city_code": ["LHE", "KSR"], "day": [day, day], "pm25": [174.0, 168.0],
                "level": [4, 4], "source": ["forecast", "corrected_cams"],
                "forecast_input_day_status": ["stale", None], "forecast_truth_age_days": [18, None],
            }
        )
    )  # fmt: skip
    p = overview.points(TODAY, o, day).set_index("city_code")
    assert dict(p["shape"]) == {"LHE": "p", "KSR": "p", "LRK": "n", "SGD": "n", "TUK": "n"}
    assert p.loc["LHE", "warn"] and not p.loc["KSR", "warn"]
    assert p["pm"].dropna().to_dict() == {"LHE": 174.0, "KSR": 168.0}  # values as in the feed
    assert "KSR" in p.index and pd.isna(p.loc["LRK", "pm"])  # a missing city is not filled in


def _render(tmp_path: Path, monkeypatch, lang: str):
    """The whole page on a small made-up export: two cities with a forecast, one withheld."""
    from streamlit.testing.v1 import AppTest

    now = pd.Timestamp(notify.today_pkt())
    codes = ["LHE", "FSD", "KSR"]
    days = pd.date_range(now - pd.Timedelta(days=31), now - pd.Timedelta(days=1))
    kind = {"LHE": "measured", "FSD": "calibrated", "KSR": "estimated"}
    daily = pd.DataFrame(
        [
            {
                "city_code": c, "local_date": d, "pm25_best_mean": 111.0 + 11 * i,
                "pm25_mean": 90.0, "hours_with_pm25": 24, "pm25_provenance": kind[c],
                "pm25_best_source": "cams_city" if c == "KSR" else "sensors", "sensor_check": None,
            }
            for i, c in enumerate(codes) for d in days
        ]
    )  # fmt: skip
    cities = pd.DataFrame(
        {
            "city_code": codes, "city_name": ["Lahore", "Faisalabad", "Kasur"],
            "city_name_ur": ["لاہور", "فیصل آباد", "قصور"], "province": "Punjab",
            "lat": [31.5, 31.4, 31.1], "lon": [74.3, 73.1, 74.4],
        }
    )  # fmt: skip
    fc = pd.DataFrame(
        [
            {
                "model": m, "city_code": c, "issue_date": now - pd.Timedelta(days=1),
                "target_date": now + pd.Timedelta(days=1), "lead_day": 2, "predicted_pm25": v,
                "input_day_status": st, "truth_age_days": age,
            }
            for c, v, st, age in (("LHE", 144.0, "complete", 0), ("FSD", 777.0, "stale", 18))
            for m in ("combined", "cams")
        ]
    )  # fmt: skip
    feed = {
        "outlook": [
            {"city_code": c, "day": str((now + pd.Timedelta(days=n)).date()), "pm25": 140.0 + n,
             "level": 4, "source": "corrected_cams"}
            for c in codes for n in (0, 1)
        ]
    }  # fmt: skip
    tables = {"cities": cities, "city_daily": daily, "forecasts_latest": fc}
    seen = {}
    monkeypatch.setattr(overview, "table", tables.__getitem__)
    monkeypatch.setattr(overview, "has", tables.__contains__)
    monkeypatch.setattr(overview, "alerts", lambda: feed)
    monkeypatch.setattr(overview, "city_status", lambda: None)
    monkeypatch.setattr(overview.st, "page_link", lambda *a, **k: None)
    monkeypatch.setitem(nav.PAGES, "notify", None)
    real = overview.forecast_chart
    monkeypatch.setattr(
        overview, "forecast_chart", lambda d, phone: (seen.update(d=d), real(d, phone))[1]
    )

    def script(lang):
        import streamlit as st
        from views import overview

        st.session_state["lang"] = lang
        overview.render()

    at = AppTest.from_function(script, kwargs={"lang": lang}).run(timeout=60)
    return at, seen


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_page_renders_and_never_shows_a_withheld_forecast(tmp_path, monkeypatch, lang):
    at, seen = _render(tmp_path, monkeypatch, lang)
    assert not at.exception, at.exception
    text = " ".join(m.value for m in at.markdown)
    name = {"en": "Faisalabad", "ur": "فیصل آباد"}[lang]
    assert list(seen["d"]["city_code"]) == ["LHE"]  # only the forecast that may be shown
    assert "777" not in text  # the withheld number is nowhere, its reason is
    held = next(m.value for m in at.markdown if "td-held" in m.value)
    assert name in held
    for value in ("111", "122", "133"):
        assert value in text
    rows = [m.value for m in at.markdown if "class='td-row'" in m.value]
    assert len(rows) == 3 and "td-mk e" in rows[0] and "133" in rows[0]  # Kasur: estimate, first
    # the list is grouped by air level: each heading has its colour, name, range and city count
    groups = [m.value for m in at.markdown if "td-grp" in m.value]
    assert len(groups) == 2 and "126–225" in groups[0] and "56–125" in groups[1]
    assert len(at.dataframe) == 1 and len(at.expander) == 2  # table view and explanation stay


def test_days_without_data_stay_empty_in_the_30_day_bars():
    latest = pd.Timestamp("2026-12-23")
    d = pd.DataFrame(
        {
            "local_date": pd.to_datetime(["2026-12-20", "2026-12-23"]),
            "pm25_best_mean": [50.0, 150.0], "pm25_provenance": ["measured", "estimated"],
        }
    )  # fmt: skip
    out = overview.month_bars(d, "Lahore", latest)
    assert out.count("<i ") == 30 and out.count("border:0") == 28
    assert "class='s'" in out and "class='e'" in out
