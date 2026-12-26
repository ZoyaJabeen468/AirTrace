"""The Get alerts page in the dark design: the way to the alerts, the check of a message and the
outlook of every city say exactly what the alert feed says."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
DASH = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASH))

import i18n  # noqa: E402
import style  # noqa: E402

TODAY, TOMORROW = "2026-12-24", "2026-12-25"
URL = "https://data.example/open"


def row(code, day, pm, source="forecast", **more):
    lv = style.level(pm)
    return {"city_code": code, "day": day, "pm25": pm, "level": lv, "source": source, **more}


FEED = {
    "outlook": [
        row("LHE", TODAY, 185.4, forecast_input_day_status="complete",
            forecast_truth_age_days=0),
        row("LHE", TOMORROW, 174.0, forecast_input_day_status="complete",
            forecast_truth_age_days=0),
        row("KSR", TODAY, 412.9, "corrected_cams"),
        row("KSR", TOMORROW, 168.0, "corrected_cams"),
        row("FSD", TODAY, 220.0, forecast_input_day_status="complete",
            forecast_truth_latest_date="2026-12-05",
            forecast_truth_age_days=18),
        row("UET", TODAY, 42.0, forecast_input_day_status="complete",
            forecast_truth_age_days=0),
        row("LHE", "2026-12-23", 999.0, forecast_input_day_status="complete",
            forecast_truth_age_days=0),  # past: never shown
    ],
    "alerts": [
        {"code": "LHE-2612240157", "title": "Lahore: Very unhealthy air",
         "issued_at_utc": "2026-12-23T20:57:00Z", "message_en": "Lahore <b>175</b>.\n\nStay in.",
         "message_ur": "لاہور 175۔"},
        {"code": "KSR-2612240157", "title": "Kasur: Hazardous air",
         "issued_at_utc": "2026-12-23T20:57:00Z", "message_en": "Kasur.", "message_ur": "قصور۔"},
    ],
}  # fmt: skip


def page_script(dash, feed, lang, today, url):
    import sys

    sys.path.insert(0, dash)
    import pandas as pd
    import streamlit as st
    from views import notify

    st.session_state.setdefault("lang", lang)
    codes = {"LHE": "Lahore", "KSR": "Kasur", "FSD": "Faisalabad", "UET": "Quetta"}
    cities = pd.DataFrame(
        {"city_code": list(codes), "city_name": list(codes.values()),
         "city_name_ur": [f"شہر {c}" for c in codes]}
    )  # fmt: skip
    notify.table = lambda name: cities.copy()
    notify.alerts = lambda: feed
    notify.base_url = lambda: url
    real = notify.today_pkt
    notify.today_pkt = lambda: pd.Timestamp(today).date()
    try:
        notify.page_top("**now**")
        notify.render()
    finally:
        notify.today_pkt = real


def open_page(lang="en", feed=FEED, verify=None, url=URL, **state):
    from streamlit.testing.v1 import AppTest

    kw = {"dash": str(DASH), "feed": feed, "lang": lang, "today": TODAY, "url": url}
    at = AppTest.from_function(page_script, kwargs=kw)
    for k, v in state.items():
        at.session_state[k] = v
    if verify:
        at.query_params["verify"] = verify
    return ok(at.run(timeout=60))


def ok(at):
    assert not at.exception, at.exception
    return at


def page_html(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def words(text: str) -> str:
    seen = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
    return re.sub(r" (?=[,.،۔])", "", seen).replace("\u2060", "")


def rows(page: str) -> dict[str, str]:
    return dict(re.findall(r"<tr><th scope='row'>(.*?)</th>(.*?)</tr>", page))


def links(at) -> list[str]:
    return [b.proto.url for b in at.get("link_button")]


def test_the_outlook_lists_every_city_worst_first_with_its_days_and_source():
    shown = rows(page_html(open_page()))
    assert list(shown) == ["Kasur", "Faisalabad", "Lahore", "Quetta"]
    kasur, lahore = words(shown["Kasur"]), words(shown["Lahore"])
    assert kasur == "413 Hazardous 168 Very unhealthy Computer estimate, corrected"
    assert lahore == "185 Very unhealthy 174 Very unhealthy Our forecast"
    assert "td-mk e" in shown["Kasur"] and "td-mk p" in shown["Lahore"]
    assert "td-warn" not in shown["Lahore"]
    # one day missing, and old input data: both are said
    assert words(shown["Faisalabad"]) == (
        "220 Very unhealthy – ⚠ Our forecast · Sensor data too old"
    )
    assert "td-warn" in shown["Faisalabad"]


def test_the_days_are_named_and_past_days_never_shown():
    page = page_html(open_page())
    assert "Today · Thu 24 Dec 2026" in page and "Tomorrow · Fri 25 Dec 2026" in page
    assert "data-k='Today'" in page  # the short word on phones
    assert "999" not in page


def test_the_full_sentence_about_old_input_data_is_kept():
    at = open_page()
    assert at.expander[0].label == i18n.STR["al_about"][0]
    notes = next(m.value for m in at.markdown if "nt-notes" in m.value)
    assert "Faisalabad" in notes and "18 days old" in notes and notes.count("<li>") == 1


def test_no_outlook_means_no_table():
    at = open_page(feed=None)
    assert not rows(page_html(at)) and not at.expander
    assert len(links(at)) == 2  # the way to the alerts stays


def test_steps_and_buttons_lead_to_the_chosen_city():
    at = open_page(city="KSR")
    page = page_html(at)
    assert "<code dir='ltr'>airtrace-pk-kasur</code>" in page
    assert "<code dir='ltr'>airtrace-pk</code>" in page and "`" not in page
    assert page.count("class='no'") == 3
    assert links(at) == ["https://ntfy.sh/airtrace-pk-kasur", "https://ntfy.sh/airtrace-pk"]
    ok(at.selectbox[0].select("UET").run())
    assert links(at)[0] == "https://ntfy.sh/airtrace-pk-quetta"
    at.session_state["lang"] = "ur"
    ok(at.run())
    assert links(at)[0] == "https://ntfy.sh/airtrace-pk-quetta"  # kept in the other language


def test_the_feed_link_is_there_only_when_the_data_has_an_address():
    assert f"href='{URL}/alerts.xml'" in page_html(open_page())
    assert "alerts.xml" not in page_html(open_page(url=None))


def test_a_real_code_shows_the_official_text_and_a_wrong_one_a_warning():
    at = open_page()
    assert "nt-said" not in page_html(at)
    ok(at.text_input[0].input(" lhe-2612240157 ").run())
    page = page_html(at)
    assert i18n.STR["verify_ok"][0] in words(page)
    assert "24 Dec 2026" in page and "01:57 PKT" in page  # Pakistan time
    assert "&lt;b&gt;175&lt;/b&gt;" in page and "\n\nStay" not in page  # shown as text
    at.session_state["lang"] = "ur"
    ok(at.run())
    assert "لاہور 175۔" in page_html(at)  # the code stays when the language changes
    ok(at.text_input[0].input("LHE-0000000000").run())
    page = page_html(at)
    assert "nt-said bad" in page and i18n.STR["verify_none"][1] in words(page)
    assert "nt-found" not in page
    ok(at.text_input[0].input("").run())
    assert "nt-said" not in page_html(at)


def test_a_press_redraws_only_its_own_part():
    from views import notify

    for part in (notify.verify, notify.how_to):
        assert hasattr(part, "__wrapped__"), part  # @st.fragment


def test_the_link_in_a_message_is_answered_first():
    at = open_page(verify="PK-2612240157")  # the summary: every alert of that run
    page = page_html(at)
    assert page.count("<article>") == 2
    assert page.index(i18n.STR["verify_title"][0]) < page.index(i18n.STR["notify_how"][0])
    plain = page_html(open_page())
    assert plain.index(i18n.STR["notify_how"][0]) < plain.index(i18n.STR["verify_title"][0])


@pytest.mark.parametrize("lang", ["en", "ur"])
def test_the_wording_is_there_in_both_languages(lang):
    i = int(lang == "ur")
    at = open_page(lang)
    seen = words(page_html(at))
    for key in ("notify_title", "notify_intro", "notify_how", "notify_note", "verify_title",
                "verify_intro", "notify_outlook", "al_outlook_sub", "al_basis"):  # fmt: skip
        assert " ".join(i18n.STR[key][i].replace("**", "").split()) in seen, key
    assert i18n.STR["notify_star"][i].removeprefix("○ ") in seen
    assert at.selectbox[0].label == i18n.STR["al_step_city"][i]
    assert at.text_input[0].label == i18n.STR["verify_input"][i]
    assert at.button[0].label == i18n.STR["verify_go"][i]


def test_the_page_wears_the_dark_design():
    assert '"notify": notify.page_top' in (DASH / "frame.py").read_text(encoding="utf-8")
