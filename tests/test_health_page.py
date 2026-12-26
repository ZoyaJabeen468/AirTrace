"""The Health advice page in the dark design: every sentence and every city of the old page is still
there, and a number's source is said next to the city."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("streamlit")
DASH = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASH))

import health_text  # noqa: E402
import i18n  # noqa: E402
import style  # noqa: E402
import theme_expert  # noqa: E402
import theme_pages  # noqa: E402
import theme_today  # noqa: E402

# code -> (value, kind of number); on the edges of the levels, where a slip would show
CITIES = {
    "LHE": (225.5, "calibrated"), "KHI": (225.4, "measured"), "UET": (55.5, "mixed"),
    "ISB": (55.4, "estimated"), "PEW": (9.0, "measured"), "MUX": (9.1, "estimated"),
}  # fmt: skip


def page_script(dash, data, lang):
    import io
    import sys

    sys.path.insert(0, dash)
    import pandas as pd
    import streamlit as st
    from views import health

    st.session_state["lang"] = lang
    tables = {k: pd.read_json(io.StringIO(v), orient="split") for k, v in data.items()}
    tables["city_daily"]["local_date"] = pd.to_datetime(tables["city_daily"]["local_date"])
    health.table = lambda name: tables[name].copy()
    health.page_top("**now**")
    health.render()


def render(lang="en", values=None):
    from streamlit.testing.v1 import AppTest

    values = values or CITIES
    codes = list(values)
    cities = pd.DataFrame(
        {"city_code": codes, "city_name": [f"City {c}" for c in codes],
         "city_name_ur": [f"شہر {c}" for c in codes]}
    )  # fmt: skip
    days = [
        {"city_code": c, "local_date": day, "hours_with_pm25": hours, "pm25_best_mean": v,
         "pm25_provenance": kind}
        for c, (now, kind) in values.items()
        # the day before (other values) and the unfinished day must not be used
        for day, hours, v in (("2026-12-22", 24, 1.0), ("2026-12-23", 24, now),
                              ("2026-12-24", 9, 500.0))
    ]  # fmt: skip
    data = {k: v.to_json(orient="split") for k, v in
            {"cities": cities, "city_daily": pd.DataFrame(days)}.items()}  # fmt: skip
    kw = {"dash": str(DASH), "data": data, "lang": lang}
    at = AppTest.from_function(page_script, kwargs=kw).run(timeout=60)
    assert not at.exception, at.exception
    return "\n".join(m.value for m in at.markdown)


def words(page: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


def rungs(page: str) -> list[str]:
    ladder = page.split("<ol class='hl-steps'>")[1].split("</ol>")[0]
    return ["<li><div class='rung'" + x for x in ladder.split("<li><div class='rung'")[1:]]


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_every_sentence_of_the_advice_is_on_the_page(lang):
    i, seen = int(lang == "ur"), words(render(lang))
    pairs = [health_text.SOURCE]
    for level in health_text.LEVELS.values():
        pairs += [level["who"], *level["do"]]
    for name, points in health_text.TIPS:
        pairs += [name, *points]
    for pair in pairs:
        assert " ".join(pair[i].split()) in seen, pair[0]
    for c in style.CATEGORIES:
        assert c[i] in seen
    for key in ("health_title", "health_who", "health_today", "health_tips", "advice", "td_kind_s",
                "kind_mixed", "kind_estimated"):  # fmt: skip
        assert i18n.STR[key][i] in seen, key


def test_every_city_stands_at_its_level_with_the_source_of_its_number():
    steps = rungs(render())
    assert len(steps) == 6  # worst first
    where = {5: ["LHE"], 4: ["KHI"], 3: ["UET"], 2: ["ISB"], 1: ["MUX"], 0: ["PEW"]}
    sign = {"measured": "s", "calibrated": "s", "mixed": "m", "estimated": "e"}
    for place, step in enumerate(steps):
        level = 5 - place
        assert style.CATEGORIES[level][0] in step and style.DARK_COLORS[level] in step
        assert f"<b>{len(where[level])}</b><span>city</span>" in step
        for code in CITIES:
            shown = f"<i class='td-mk {sign[CITIES[code][1]]}' aria-hidden='true'></i>City {code}<"
            assert (shown in step) == (code in where[level]), (code, level)


def test_empty_levels_say_none_and_counts_are_words():
    steps = rungs(render(values={"LHE": (60, "measured"), "KHI": (70, "measured")}))
    assert "<b>2</b><span>cities</span>" in steps[2]
    assert "<b>0</b><span>cities</span>" in steps[0]
    assert steps[0].count(f"<p class='hl-at'>{i18n.STR['health_none'][0]}</p>") == 1


def test_a_city_without_a_number_is_named_and_gets_no_level():
    page = render(values={**CITIES, "SKZ": (None, "unavailable")})
    assert not any("City SKZ" in s for s in rungs(page))
    assert "No data: City SKZ" in words(page)
    assert "No data" not in words(render())


def test_the_rescue_number_stands_out_and_dots_stay_for_sensors():
    page = render()
    assert "<b dir='ltr'>1122</b>" in page
    css = theme_pages.CSS_PAGES
    assert 'list-style-type: "–  "' in css and "disc" not in css


def test_style_variables_exist_and_no_air_level_colour_is_borrowed():
    css = theme_pages.CSS_PAGES + theme_pages.CSS_PAGES_UR
    known = set(re.findall(r"(--[\w-]+)\s*:", theme_today.CSS_TODAY + theme_expert.CSS_EXPERT))
    assert set(re.findall(r"var\((--[\w-]+)", css)) <= known
    assert css.count("{") == css.count("}")
    used = {c.lower() for c in re.findall(r"(?:#|%23)([0-9a-fA-F]{6})", css)}
    assert not used & {c.lstrip("#") for c in style.DARK_COLORS}
    # the drawing cannot read a variable, so its colour is written out: the same sand
    assert used <= {style.DARK["caution"].lstrip("#")}


def test_the_page_wears_the_dark_design():
    app = (DASH / "frame.py").read_text(encoding="utf-8")
    assert '"health": health.page_top' in app
