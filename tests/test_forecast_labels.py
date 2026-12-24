"""P0.3 step 6: every forecast says that it is a prediction, for which day, when it was made
and from data up to which day, and never more than was recorded."""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("altair")
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

DASH = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASH))

import ui  # noqa: E402

ISSUED = pd.Timestamp("2026-12-24 10:35:12")  # UTC: 15:35 in Pakistan


def forecasts() -> pd.DataFrame:
    """LHE complete, FSD stale, PEW from before provenance was recorded, KSR CAMS only."""
    made = {
        "LHE": (ISSUED, date(2026, 12, 23), 0.0, "complete"),
        "FSD": (ISSUED, date(2026, 12, 5), 18.0, "stale"),
        "PEW": (pd.NaT, None, None, None),
    }
    rows = []
    for ahead, target in ((1, date(2026, 12, 24)), (2, date(2026, 12, 25))):
        for code in ("LHE", "FSD", "PEW", "KSR"):
            base = {"city_code": code, "issue_date": date(2026, 12, 23), "target_date": target,
                    "lead_day": ahead}  # fmt: skip
            rows.append(base | {"model": "cams", "predicted_pm25": 90.0})
            if code in made:
                at, truth, age, status = made[code]
                rows.append(
                    base
                    | {"model": "combined", "predicted_pm25": 171.0, "issued_at_utc": at,
                       "truth_latest_date": truth, "truth_age_days": age,
                       "input_day_status": status}
                )  # fmt: skip
    return pd.DataFrame(rows)


def city_script(dash: str, data: str, code: str, lang: str, today: str):
    import sys

    import pandas as pd
    import streamlit as st

    sys.path.insert(0, dash)
    st.session_state["lang"] = lang
    import views.city as city
    from views import notify

    real = notify.today_pkt
    notify.today_pkt = lambda: pd.Timestamp(today).date()
    try:
        city.forecast_section(pd.read_parquet(data), code, pd.Timestamp("2026-12-24"), {})
    finally:
        notify.today_pkt = real


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    path = tmp_path_factory.mktemp("labels") / "forecasts_latest.parquet"
    forecasts().to_parquet(path, index=False)
    return str(path)


def cards(data, code, lang="en", today="2026-12-24"):
    at = AppTest.from_function(
        city_script,
        kwargs={"dash": str(DASH), "data": data, "code": code, "lang": lang, "today": today},
    )
    at.run(timeout=30)
    assert not at.exception, at.exception
    found = [m.value for m in at.markdown if "aq-card" in m.value]
    return found, " ".join(c.value for c in at.caption)


def test_a_card_says_what_day_when_made_and_from_which_data(data):
    (first, second), _ = cards(data, "LHE")
    assert "Prediction, not a measurement" in first
    assert "<h3>Today<span class='aq-date'>Thu 24 Dec 2026</span></h3>" in first
    assert "<h3>Tomorrow<span class='aq-date'>Fri 25 Dec 2026</span></h3>" in second
    line = "Made 24 Dec 15:35 (Pakistan time) · qualifying sensor data up to 23 Dec 2026"
    assert line in first and line in second


def test_the_day_word_follows_the_reader_not_the_lead_day(data):
    # the same published file, read a day later: "Today" has moved on
    (first, second), _ = cards(data, "LHE", today="2026-12-25")
    assert (
        "Yesterday<span class='aq-date'>Thu 24 Dec" in first
        and "Today<span class='aq-date'>Fri 25 Dec" in second
    )
    # an old file never claims to be about today
    (first, second), _ = cards(data, "LHE", today="2026-12-30")
    assert "<h3>Thu 24 Dec 2026</h3>" in first and "<h3>Fri 25 Dec 2026</h3>" in second


def test_a_withheld_forecast_shows_its_old_data_but_still_no_number(data):
    (first, _), notes = cards(data, "FSD")
    assert "temporarily withheld" in first and "171" not in first
    assert "qualifying sensor data up to 05 Dec 2026" in first
    assert "at least 3 sensors" in notes  # why newer readings do not count


def test_nothing_is_invented_where_nothing_was_recorded(data):
    for code in ("PEW", "KSR"):  # an older forecast of ours; the computer estimate only
        (first, _), notes = cards(data, code)
        assert "Made" not in first and "sensor data up to" not in first
        assert "Today" in first
        assert "at least 3 sensors" not in notes
    assert "Prediction, not a measurement" not in first  # CAMS is not our prediction
    assert "Computer estimate" in first


def test_urdu_cards(data):
    (first, second), _ = cards(data, "LHE", lang="ur")
    assert (
        "آج<span class='aq-date'>جمعرات 24 دسمبر 2026" in first
        and "کل<span class='aq-date'>جمعہ 25 دسمبر 2026" in second
    )
    assert "پیش گوئی، پیمائش نہیں" in first and "قابلِ اعتماد سینسر ڈیٹا 23 دسمبر 2026 تک" in first
    assert not re.search(r"Made|Today|Thu|Pakistan", first)


def test_day_words(monkeypatch):
    monkeypatch.setattr(ui, "ur", lambda: False)
    monkeypatch.setattr(ui, "t", lambda key: ui.STR[key][0])
    today = date(2026, 12, 31)
    words = {date(2026, 12, 30): "Yesterday", today: "Today", date(2027, 1, 1): "Tomorrow",
             date(2027, 1, 2): "Day after tomorrow", date(2027, 1, 3): "",
             date(2026, 12, 29): ""}  # fmt: skip
    assert {d: ui.day_word(d, today) for d in words} == words
