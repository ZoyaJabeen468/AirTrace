"""Words explained in the dark design: every term, word for word, in both languages; the six air
levels; and drawings that say the same as the text and the code."""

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
import provenance  # noqa: E402
import style  # noqa: E402
from views import words as page  # noqa: E402


def page_script(dash, lang):
    import sys

    sys.path.insert(0, dash)
    import streamlit as st
    from views import words

    st.session_state.setdefault("lang", lang)
    words.page_top("**now**")
    words.render()


def open_page(lang="en") -> str:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_function(page_script, kwargs={"dash": str(DASH), "lang": lang})
    at.run(timeout=60)
    assert not at.exception, at.exception
    return "\n".join(m.value for m in at.markdown)


def plain(text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def entries(shown: str) -> dict[str, tuple[str, str]]:
    """id -> (term, explanation) as shown."""
    found = re.findall(r"<div id='(word-\d+)'><dt>(.*?)</dt><dd>(.*?)</dd>", shown, re.S)
    return {i: (plain(a), b) for i, a, b in found}


def test_every_term_is_in_exactly_one_group():
    grouped = [en for _, group in page.GROUPS for en in group]
    assert sorted(grouped) == sorted(w[0] for w in i18n.WORDS)
    assert set(page.DRAWN) <= set(grouped)


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_every_term_is_shown_word_for_word(lang):
    k = 2 * (lang == "ur")
    shown = entries(open_page(lang))
    assert len(shown) == len(i18n.WORDS) == 13
    for i, w in enumerate(i18n.WORDS):
        term, said = shown[f"word-{i}"]
        assert term == w[k]
        # the signs in the wording are drawn; nothing else may differ
        assert plain(said) == " ".join(re.sub(r"[●◐○]", " ", w[k + 1]).split())


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_source_signs_stand_beside_their_words(lang):
    text = i18n.WORDS[7][1 + 2 * (lang == "ur")]
    said = entries(open_page(lang))["word-7"][1]
    drawn = re.findall(r"<i class='td-mk (\w)'", said)
    assert drawn == [{"●": "s", "◐": "m", "○": "e"}[c] for c in re.findall("[●◐○]", text)]
    assert drawn == ["s", "s", "m", "e"]


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_list_of_terms_leads_to_each_one(lang):
    shown = open_page(lang)
    links = dict(re.findall(r"<a href='#(word-\d+)'>(.*?)</a>", shown))
    assert {i: plain(x) for i, x in links.items()} == {
        i: term for i, (term, _) in entries(shown).items()
    }


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_six_levels_have_name_range_and_colour(lang):
    shown = open_page(lang)
    steps = re.findall(
        r"background:(#\w+)' aria-hidden='true'></i><b>(.*?)</b><bdi.*?>(.*?)</bdi>", shown
    )
    assert [s[0] for s in steps] == style.DARK_COLORS
    assert [s[1] for s in steps] == [c[lang == "ur"] for c in style.CATEGORIES]
    assert [s[2] for s in steps] == ["0–9", "9–35", "36–55", "56–125", "126–225", "226+"]
    for key in ("words_title", "words_intro", "words_levels", "words_levels_sub", "words_terms",
                "wd_numbers", "td_from", "wd_rest", "wd_hair", "wd_dot", "wd_dia"):  # fmt: skip
        assert plain(i18n.STR[key][lang == "ur"]) in plain(shown), key


def test_the_drawings_agree_with_the_text_and_the_code():
    shown = open_page()
    big, dot = re.search(r"r='75'", shown), re.search(r"r='2.5'", shown)
    assert big and dot and 75 / 2.5 == 30 and "30 times thinner" in i18n.WORDS[0][1]
    ages = plain(shown.split("class='wd-ages'")[1].split("</div>")[0])
    assert ages.endswith("16 h 28 h 7 d")
    hours = (provenance.FRESH_H, provenance.DELAYED_H, provenance.UNAVAILABLE_H // 24)
    assert hours == (16, 28, 7)
    assert "within 16 hours" in i18n.WORDS[8][1] and "up to 28 hours" in i18n.WORDS[8][1]
    limit = shown.split("class='wd-limit'")[1].split("</div>")[0]
    assert limit.count("<i></i>") == 1 + 6 and "<b>15</b>" in limit and "<b>90</b>" in limit


def test_every_page_of_the_site_now_wears_the_dark_design():
    app = (DASH / "frame.py").read_text(encoding="utf-8")
    listed = set(re.findall(r'^ +\("(\w+)", \w+\.render', app, re.M))
    dark = set(re.findall(r'^ +"(\w+)": \w+\.page_top', app, re.M))
    assert listed == dark and len(listed) == 11


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_a_second_visitor_at_the_same_moment_does_not_change_the_frame(monkeypatch, lang):
    """The list of pages in nav.py is shared by all visitors. When another visitor's page load
    refills it in the middle of ours, ours must still get the dark frame (it once came out in the
    old light one, or without the page it was looking for)."""
    import frame
    import fresh
    import nav
    import streamlit as st
    from streamlit.testing.v1 import AppTest
    from views import overview

    now = "2026-12-26T00:00:00+00:00"
    # app.py must run these modules, with the stand-ins below, and not load them once more
    loaded = (fresh.stamp(DASH), fresh._ours(DASH))
    monkeypatch.setitem(fresh._state().sets, DASH, loaded)
    monkeypatch.setattr(frame, "metadata", lambda: {"refreshed_at_utc": now})
    monkeypatch.setattr(frame, "data_age_hours", lambda *a: 1.0)
    monkeypatch.setattr(frame, "alert_feed", lambda: None)
    # the title row asks for the newest day; no data files here, as on GitHub's test machine
    day = {"local_date": pd.Timestamp("2026-12-25"), "city_code": "LHE", "hours_with_pm25": 24}
    days = pd.DataFrame([day])
    monkeypatch.setattr(overview, "table", lambda name: days)
    monkeypatch.setattr(overview, "render", lambda: st.markdown("the page itself"))
    real, places = st.navigation, []

    def navigation(sections, position):
        places.append(position)
        found = real(sections, position=position)
        for name in list(nav.PAGES):  # the other visitor
            nav.PAGES[name] = st.Page(lambda: None, title="other", url_path=f"{name}")
        return found

    monkeypatch.setattr(st, "navigation", navigation)
    at = AppTest.from_file(str(DASH / "app.py"))
    at.session_state["lang"] = lang
    at.run(timeout=60)
    assert not at.exception, at.exception
    assert places == ["top", "sidebar"]
    shown = "\n".join(m.value for m in at.markdown)
    assert re.search(r"<div class='td-head", shown) and "<div class='aq-status" not in shown
    assert "the page itself" in shown
