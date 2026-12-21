"""AirTrace dashboard (Module 9): air quality, fires, forecasts, data reliability and
alerts for 20 Pakistani cities, in English and Urdu. It reads only the open dataset, so
what you see is what you can download.

    streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))


def forget_changed_modules(folder: Path) -> list[str]:
    """Streamlit Cloud pulls new code into the running app but can keep OLD copies of our
    own modules in memory (a new page then fails to import a new name). If any of our files
    changed since it was loaded, drop all of ours so the imports below load them fresh."""
    import time

    ours = {
        name: mod
        for name, mod in list(sys.modules.items())
        if name != "__main__"
        and getattr(mod, "__file__", None)
        and Path(mod.__file__).resolve().is_relative_to(folder.resolve())
    }
    changed = [
        n for n, m in ours.items()
        if Path(m.__file__).stat().st_mtime > getattr(m, "_airtrace_loaded", time.time())
    ]  # fmt: skip
    if changed:
        for name in ours:
            del sys.modules[name]
    return changed


def mark_loaded(folder: Path) -> None:
    import time

    for mod in list(sys.modules.values()):
        f = getattr(mod, "__file__", None)
        if f and Path(f).resolve().is_relative_to(folder.resolve()):
            if not hasattr(mod, "_airtrace_loaded"):
                mod._airtrace_loaded = time.time()


forget_changed_modules(Path(__file__).parent)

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
    notify,
    open_data,
    overview,
    reliability,
    words,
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


def smog_banner() -> None:
    """Fix 6: one line on every page when unhealthy air is expected today (else tomorrow)."""
    from loader import alerts, table
    from ui import city_names, ltr

    o = notify.outlook(alerts())
    if o.empty:
        return
    for day, word in ((notify.today_pkt(), "banner_today"),
                      (notify.today_pkt() + timedelta(days=1), "banner_tomorrow")):  # fmt: skip
        d = o[o["day"] == day]
        bad = d[d["level"] >= 3]
        if len(bad):
            names = city_names(table("cities"))
            w = bad.loc[bad["pm25"].idxmax()]
            # P0-2b: a corrected-CAMS value is a model estimate: say so, never imply a sensor
            est = f", {t('banner_est')}" if w.get("source") == "corrected_cams" else ""
            name = names.get(w["city_code"], w["city_code"])
            worst = f"{name} ({ltr(f'{w.pm25:.0f}')}{est})"
            st.warning(t("banner", when=t(word), n=len(bad), m=len(d), worst=worst), icon="😷")
            st.page_link(nav.PAGES["notify"], label=t("banner_link"), icon="🔔")
            return


head, switch = st.columns([5, 1], vertical_alignment="center")
age_h = data_age_hours(metadata()["refreshed_at_utc"])
with head:
    # <bdi> keeps the date in its own left-to-right order inside Urdu text
    # shown in Pakistan time (UTC+5, no daylight saving), like every day and hour on the site
    utc = pd.Timestamp(metadata()["refreshed_at_utc"])
    pkt = (utc if utc.tzinfo else utc.tz_localize("UTC")).tz_convert("Asia/Karachi")
    when = "<bdi dir='ltr'>" + pkt.strftime("%Y-%m-%d %H:%M") + "</bdi>"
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

# url_path is fixed, so links keep working whichever language the titles are in.
# Pages for everyone come first; pages that need some data background are grouped apart.
specs = [
    ("overview", overview.render, "🗺️", True, "all"),
    ("city", city.render, "🏙️", False, "all"),
    ("health", health.render, "🩺", False, "all"),
    ("compare", compare.render, "📈", False, "all"),
    ("fires", fires.render, "🔥", False, "all"),
    ("notify", notify.render, "🔔", False, "all"),
    ("words", words.render, "📖", False, "all"),
    ("forecasts", forecasts.render, "🔮", False, "expert"),
    ("reliability", reliability.render, "✅", False, "expert"),
    ("alerts", alerts.render, "🚨", False, "expert"),
    ("open", open_data.render, "⬇️", False, "expert"),
]
nav.PAGES.clear()
sections: dict[str, list] = {t("section_all"): [], t("section_expert"): []}
for name, fn, icon, default, group in specs:
    nav.PAGES[name] = st.Page(
        fn, title=t(f"page_{name}"), icon=icon, url_path=name, default=default
    )
    sections[t(f"section_{group}")].append(nav.PAGES[name])
page = st.navigation(sections, position="top")
# on phones Streamlit folds the top menu away, so show the everyday pages as a swipeable row
with st.container(horizontal=True, key="mobile_nav"):
    for p in sections[t("section_all")]:
        st.page_link(p, label=p.title, icon=p.icon)
smog_banner()
if age_h > STALE_AFTER_HOURS:  # Fix 5: never show old numbers as if they were today's
    st.warning(t("stale", hours=f"{age_h:.0f}"), icon="⏳")
mark_loaded(Path(__file__).parent)
page.run()

st.divider()
st.caption(t("footer"))
