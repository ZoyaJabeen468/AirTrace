"""The Compare cities page in the dark design: the same numbers as before, gaps stay gaps, and every
city says where its numbers come from."""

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

import i18n  # noqa: E402
import style  # noqa: E402

DAYS = pd.date_range("2026-10-01", "2026-12-23")
CODES = ["LHE", "KHI", "ISB", "PEW", "DIK", "KSR"]


def daily() -> pd.DataFrame:
    """Six cities. Karachi misses two days, Kasur is half estimated, D. I. Khan fully."""
    rows = []
    for k, code in enumerate(CODES):
        for i, day in enumerate(DAYS):
            kind = "calibrated"
            if code == "DIK" or (code == "KSR" and i % 2):
                kind = "estimated"
            value = 9.0 if i == len(DAYS) - 1 else 40.0 + 10 * k + (i % 7) * 20
            if code == "KHI" and day.strftime("%m-%d") in ("12-10", "12-12"):
                value, kind = None, "unavailable"
            rows.append((code, day, 24, value, kind))
        # the unfinished day must never be used
        rows.append((code, DAYS[-1] + pd.Timedelta(days=1), 5, 999.0, "measured"))
    return pd.DataFrame(
        rows,
        columns=["city_code", "local_date", "hours_with_pm25", "pm25_best_mean", "pm25_provenance"],
    )


def page_script(dash, data, lang):
    import io
    import sys

    sys.path.insert(0, dash)
    import pandas as pd
    import streamlit as st
    from views import compare

    st.session_state.setdefault("lang", lang)
    tables = {k: pd.read_json(io.StringIO(v), orient="split") for k, v in data.items()}
    tables["city_daily"]["local_date"] = pd.to_datetime(tables["city_daily"]["local_date"])
    compare.table = lambda name: tables[name].copy()
    compare.page_top("**now**")
    compare.render()


def open_page(lang="en", **state):
    from streamlit.testing.v1 import AppTest

    cities = pd.DataFrame(
        {"city_code": CODES, "city_name": [f"City {c}" for c in CODES],
         "city_name_ur": [f"شہر {c}" for c in CODES]}
    )  # fmt: skip
    tables = {"cities": cities, "city_daily": daily()}
    data = {k: v.to_json(orient="split", date_format="iso") for k, v in tables.items()}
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


def rows(at) -> dict[str, list[str]]:
    body = page_html(at).split("<tbody>")[1].split("</tbody>")[0]
    out = {}
    for tr in body.split("<tr>")[1:]:
        cells = [words(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr)]
        out[cells[0]] = cells[1:]
    return out


@pytest.mark.parametrize("days", [30, 90])
def test_the_summary_gives_the_numbers_of_the_data(days):
    at = open_page(compare_period=days, compare_cities=["LHE", "KHI", "DIK", "KSR"])
    d = daily()
    d = d[(d["local_date"] <= DAYS[-1]) & (d["local_date"] > DAYS[-1] - pd.Timedelta(days=days))]
    shown = rows(at)
    assert list(shown) == ["City LHE", "City KHI", "City DIK", "City KSR"]
    for name, cells in shown.items():
        g = d[d["city_code"] == name[-3:]]
        pm = g["pm25_best_mean"]
        sensor = int((g["pm25_provenance"] == "calibrated").sum())
        assert cells[0].split()[-1] == f"{pm.mean():.0f}"
        assert cells[1] == f"{pm.max():.0f}"
        assert cells[2] == str(int((pm >= 55.5).sum()))
        assert cells[3] == f"{sensor} of {pm.count()}"


def test_the_days_at_each_level_add_up_and_small_counts_are_said_in_words():
    page = page_html(open_page(compare_cities=["LHE"]))
    bar = re.search(r"<div class='cmp-bar' role='img' aria-label='([^']*)'>(.*?)</div>", page)
    said = {k: int(v) for k, v in re.findall(r"([A-Z][a-z ]+): (\d+) days?", bar[1])}
    pm = daily().query("city_code == 'LHE' and local_date <= @DAYS[-1]")["pm25_best_mean"]
    names = [c[0] for c in style.CATEGORIES]
    assert said == {names[k]: int(n) for k, n in pm.map(style.level).value_counts().items()}
    assert sum(said.values()) == len(DAYS)
    # one good day is too narrow for its number: it is written under the bar
    assert "<p class='cmp-rest'>Good: 1 day</p>" in page
    assert all(c in bar[2] for c in (style.DARK_COLORS[0], style.DARK_COLORS[3]))


def test_a_day_without_data_stays_a_gap_in_the_chart():
    sys.path.insert(0, str(DASH))
    from views import charts

    d = daily()
    mine = d[(d["city_code"] == "KHI") & (d["local_date"] <= DAYS[-1])]
    pts = mine.rename(columns={"city_code": "code", "pm25_best_mean": "pm"})
    pts = pts[["code", "local_date", "pm"]]
    city = {"code": "KHI", "name": "Karachi ●", "short": "Karachi", "colour": "#3f7fe8",
            "kind": "sensor"}  # fmt: skip
    made = charts.compare_lines(pts, [city], phone=False).to_dict()
    line = next(x for x in made["layer"] if x["mark"].get("type") == "line")
    assert line["mark"]["invalid"] is None  # broken at a gap, never bridged
    data = next(
        v for v in made["datasets"].values() if v and "lone" in v[0] and len(v) == len(DAYS)
    )
    empty = [r["local_date"][:10] for r in data if r["pm"] is None]
    assert empty == ["2026-12-10", "2026-12-12"]
    # the day between two gaps has no line to either side, so it is drawn as a dot
    assert [r["local_date"][:10] for r in data if r["lone"]] == ["2026-12-11"]
    tips = next(v for v in made["datasets"].values() if v and "v0" in v[0])
    assert [r["v0"] for r in tips].count("–") == 2


def test_names_at_the_line_ends_never_overlap_nor_leave_the_chart():
    from views.charts import label_spots

    for values in ([390, 392, 395, 400], [0, 1, 2, 3], [75, 83, 87, 186], [200, 200, 200, 200]):
        spots = sorted(label_spots(values, 400))
        assert all(b - a >= 400 * 0.065 - 1e-6 for a, b in zip(spots, spots[1:], strict=False))
        assert spots[0] >= -1e-6 and spots[-1] <= 400 + 1e-6
    assert label_spots([100, 300], 400) == [100, 300]


def test_every_city_says_where_its_numbers_come_from():
    page = page_html(open_page(compare_cities=["LHE", "KSR", "DIK"]))
    chips = page.split("<div class='cmp-chip'>")[1:]
    for chip, name, sign, said, dash in zip(
        chips, ("LHE", "KSR", "DIK"), "sme",
        ("Measured by sensors", "Partly estimated", "Computer estimate"), ("", "2 4", "9 5"),
        strict=True,
    ):  # fmt: skip
        assert f"City {name}<i class='td-mk {sign}' role='img' aria-label='{said}'" in chip
        assert f"stroke-dasharray='{dash}'" in chip
        assert "9<i class='td-sq'" in chip  # the newest full day, not the unfinished one
    assert "999" not in page


def test_the_note_about_estimates_stands_only_where_it_applies():
    note = i18n.STR["compare_note"][0]
    assert note in [c.value for c in open_page(compare_cities=["LHE", "DIK"]).caption]
    assert note not in [c.value for c in open_page(compare_cities=["LHE", "ISB"]).caption]


def test_cities_can_be_added_and_removed_and_keep_their_colours():
    at = open_page()
    assert list(rows(at)) == ["City LHE", "City KHI", "City ISB", "City PEW"]
    assert at.selectbox[0].disabled  # four is the most
    colour = dict(zip(["LHE", "KHI", "ISB", "PEW"], style.SERIES, strict=True))
    ok(at.button(key="cmp_drop_KHI").click().run())
    assert list(rows(at)) == ["City LHE", "City ISB", "City PEW"]
    assert not at.selectbox[0].disabled and "City KHI" in at.selectbox[0].options
    ok(at.selectbox[0].select("DIK").run())
    assert list(rows(at)) == ["City LHE", "City ISB", "City PEW", "City DIK"]
    assert at.selectbox[0].value is None
    page = page_html(at)
    for code in ("LHE", "ISB", "PEW"):
        assert re.search(f"background:{colour[code]}'></i>City {code}<", page), code
    assert re.search(f"background:{colour['KHI']}'></i>City DIK<", page)  # the free colour
    for code in ("LHE", "ISB", "PEW", "DIK"):
        ok(at.button(key=f"cmp_drop_{code}").click().run())
    assert i18n.STR["compare_need"][0] in words(page_html(at))


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_wording_is_there_in_both_languages(lang):
    i = int(lang == "ur")
    at = open_page(lang)
    seen = words(page_html(at)) + " ".join(b.label for b in at.button)
    for key in ("page_compare", "cmp_intro", "compare_trend", "pm25_axis", "compare_table",
                "cmp_units", "city", "mean", "worst_day", "days_unhealthy", "sensor_days",
                "compare_days", "period"):  # fmt: skip
        assert i18n.STR[key][i] in seen, key
    for c in style.CATEGORIES:
        assert c[i] in seen
    assert at.selectbox[0].label == i18n.STR["compare_pick"][i]
    assert at.selectbox[0].placeholder == i18n.STR["cmp_full"][i]


def test_city_colours_are_no_air_level_and_the_page_is_dark():
    assert len(set(style.SERIES)) == 4 and not set(style.SERIES) & set(style.DARK_COLORS)
    assert '"compare": compare.page_top' in (DASH / "frame.py").read_text(encoding="utf-8")
