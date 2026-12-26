"""AirTrace dashboard (Module 9): air quality, fires, forecasts, data reliability and
alerts for 20 Pakistani cities, in English and Urdu. It reads only the open dataset, so
what you see is what you can download.

    streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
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
from components import rich, write  # noqa: E402
from loader import STALE_AFTER_HOURS, data_age_hours, metadata, table  # noqa: E402
from loader import alerts as alert_feed  # noqa: E402
from ui import apply_dark_theme, apply_theme, city_names, day_label, ltr, t  # noqa: E402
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

st.set_page_config(
    page_title="AirTrace · Pakistan air quality", page_icon=":material/air:", layout="wide"
)
# Streamlit forgets the switch's own state when a page sends the reader to another page (a
# click on a city), so the choice is also kept under a name of ours
st.session_state.setdefault("lang", st.session_state.get("lang_kept", "en"))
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


def smog_banner(on_today: bool) -> None:
    """Fix 6: one line on every page when unhealthy air is expected today (else tomorrow). The
    Today page has the alert monitor itself (with the way to the phone alerts), so there the
    line leads to it."""
    o = notify.outlook(alert_feed())
    if o.empty:
        return
    text = notify.banner_text(o, city_names(table("cities")))
    if text:
        with st.container(key="smog_strip", horizontal=True, vertical_alignment="center"):
            more = f" [{t('td_see_monitor')}](#alert-monitor)" if on_today else ""
            st.markdown(f":material/warning: {text}{more}", width="stretch")
            if not on_today:
                st.page_link(
                    pages["notify"], label=t("banner_link"), icon=":material/notifications:"
                )


def updated() -> str:
    """When the data was last updated, in Pakistan time (UTC+5, no daylight saving) like every
    day and hour on the site."""
    utc = pd.Timestamp(metadata()["refreshed_at_utc"])
    pkt = (utc if utc.tzinfo else utc.tz_localize("UTC")).tz_convert("Asia/Karachi")
    when = f"{day_label(pkt)}, {ltr(f'{pkt:%H:%M}')}"
    return t("updated", when=when)


def status_line() -> None:
    """When the data was last updated, and what this site is not."""
    parts = (updated(), t("disclaimer"))
    write("<div class='aq-status'>" + "".join(f"<span>{rich(p)}</span>" for p in parts) + "</div>")


st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")
age_h = data_age_hours(metadata()["refreshed_at_utc"])
with st.container(key="lang_switch"):
    st.radio(
        "Language / زبان",
        ["en", "ur"],
        key="lang",
        horizontal=True,
        format_func={"en": "English", "ur": "اردو"}.get,
        label_visibility="collapsed",
    )
st.session_state["lang_kept"] = st.session_state["lang"]

# url_path is fixed, so links keep working whichever language the titles are in.
# Pages for everyone stand open in the menu; pages that need some data background are
# grouped in a list of their own.
specs = [
    ("overview", overview.render, "map", True, "all"),
    ("city", city.render, "location_city", False, "all"),
    ("health", health.render, "health_and_safety", False, "all"),
    ("compare", compare.render, "compare_arrows", False, "all"),
    ("fires", fires.render, "local_fire_department", False, "all"),
    ("notify", notify.render, "notifications", False, "all"),
    ("words", words.render, "menu_book", False, "all"),
    ("forecasts", forecasts.render, "query_stats", False, "expert"),
    ("reliability", reliability.render, "fact_check", False, "expert"),
    ("alerts", alerts.render, "campaign", False, "expert"),
    ("open", open_data.render, "download", False, "expert"),
]
# this visitor's own pages: the list in nav.py is shared by everyone who is on the site, and
# another visitor's page load can replace its entries while ours is still running
pages: dict = {}
everyone, experts = "", t("section_expert")  # "" = shown without a heading
sections: dict[str, list] = {everyone: [], experts: []}
for name, fn, icon, default, group in specs:
    pages[name] = st.Page(
        fn, title=t(f"page_{name}"), icon=f":material/{icon}:", url_path=name, default=default
    )
    sections[everyone if group == "all" else experts].append(pages[name])
nav.PAGES.update(pages)
page = st.navigation(sections, position="top")
# the dark design (menu on the left): every page has its own top
on_today = page is pages["overview"]
tops = {
    "overview": overview.page_top,
    "city": city.page_top,
    "health": health.page_top,
    "compare": compare.page_top,
    "fires": fires.page_top,
    "notify": notify.page_top,
    "words": words.page_top,
    "forecasts": forecasts.page_top,
    "reliability": reliability.page_top,
    "alerts": alerts.page_top,
    "open": open_data.page_top,
}
dark = {pages[name]: top for name, top in tops.items()}
if page in dark:
    page = st.navigation(sections, position="sidebar")
    apply_dark_theme()
# on phones Streamlit folds the top menu away, so show the everyday pages as a swipeable row
with st.container(horizontal=True, key="mobile_nav"):
    for p in [*sections[everyone], *(sections[experts] if page in dark else [])]:
        st.page_link(p, label=p.title)
if page in dark:
    dark[page](updated())
else:
    status_line()
smog_banner(on_today)
if age_h > STALE_AFTER_HOURS:  # Fix 5: never show old numbers as if they were today's
    with st.container(key="stale_strip"):
        st.markdown(f":material/schedule: {t('stale', hours=f'{age_h:.0f}')}")
mark_loaded(Path(__file__).parent)
page.run()

write("<div class='aq-foot'></div>")
st.caption(t("footer"))
