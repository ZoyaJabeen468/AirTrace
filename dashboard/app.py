"""AirTrace dashboard (Module 9): air quality, fires, forecasts, data reliability and
alerts for 20 Pakistani cities, in English and Urdu. It reads only the open dataset, so
what you see is what you can download.

    streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

import nav  # noqa: E402
from loader import STALE_AFTER_HOURS, data_age_hours, metadata  # noqa: E402
from ui import apply_theme, t  # noqa: E402
from views import (  # noqa: E402
    alerts,
    city,
    compare,
    fires,
    forecasts,
    health,
    open_data,
    overview,
    reliability,
)

st.set_page_config(page_title="AirTrace · Pakistan air quality", page_icon="🌫️", layout="wide")
st.session_state.setdefault("lang", "en")
apply_theme()

try:
    metadata()
except Exception:  # the open dataset isn't reachable (not published yet, or a hub outage)
    st.title("AirTrace · Pakistan air quality")
    st.info(
        "The data is on its way: the open dataset hasn't been published yet or can't be "
        "reached right now. Please try again in a few minutes.\n\n"
        "ڈیٹا آ رہا ہے: اوپن ڈیٹا سیٹ ابھی شائع نہیں ہوا یا اس وقت دستیاب نہیں۔ "
        "براہ کرم چند منٹ بعد دوبارہ کوشش کریں۔"
    )
    st.stop()

head, switch = st.columns([5, 1], vertical_alignment="center")
age_h = data_age_hours(metadata()["refreshed_at_utc"])
with head:
    # <bdi> keeps the date in its own left-to-right order inside Urdu text
    when = "<bdi dir='ltr'>" + metadata()["refreshed_at_utc"].replace("T", " ")[:16] + "</bdi>"
    st.markdown(
        f"<div class='aq-hero'><h1>{t('title')}</h1><p>{t('subtitle', when=when)}</p></div>",
        unsafe_allow_html=True,
    )
with switch:
    st.radio(
        "Language / زبان",
        ["en", "ur"],
        key="lang",
        horizontal=True,
        format_func={"en": "English", "ur": "اردو"}.get,
        label_visibility="collapsed",
    )

# url_path is fixed, so links keep working whichever language the titles are in
specs = [
    ("overview", overview.render, "🗺️", True),
    ("city", city.render, "🏙️", False),
    ("health", health.render, "🩺", False),
    ("compare", compare.render, "📈", False),
    ("fires", fires.render, "🔥", False),
    ("forecasts", forecasts.render, "🔮", False),
    ("reliability", reliability.render, "✅", False),
    ("alerts", alerts.render, "🚨", False),
    ("open", open_data.render, "⬇️", False),
]
nav.PAGES.clear()
for name, fn, icon, default in specs:
    nav.PAGES[name] = st.Page(
        fn, title=t(f"page_{name}"), icon=icon, url_path=name, default=default
    )
page = st.navigation(list(nav.PAGES.values()), position="top")
# on phones Streamlit folds the top menu away, so show the pages as a swipeable row
with st.container(horizontal=True, key="mobile_nav"):
    for p in nav.PAGES.values():
        st.page_link(p, label=p.title, icon=p.icon)
if age_h > STALE_AFTER_HOURS:  # Fix 5: never show old numbers as if they were today's
    st.warning(t("stale", hours=f"{age_h:.0f}"), icon="⏳")
page.run()

st.divider()
st.caption(t("footer"))
