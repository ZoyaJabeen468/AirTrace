"""Get alerts (Fix 6): today's and tomorrow's outlook per city, and how to get smog alerts
on a phone for free (ntfy: no account, no phone number)."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime, timedelta

import pandas as pd
import streamlit as st
from loader import alerts, base_url, table
from ui import badge, city_names, day_label, ltr, t

NTFY = "https://ntfy.sh"
PREFIX = "airtrace-pk"  # must match airtrace.publish.daily_alerts.topic()


def slug(name: str) -> str:  # must match airtrace.publish.daily_alerts.slug()
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def today_pkt():
    return (datetime.now(UTC) + timedelta(hours=5)).date()


def outlook(feed: dict | None) -> pd.DataFrame:
    """Rows for today and later (Pakistan time): city_code, day, pm25, level, source."""
    if not feed or not feed.get("outlook"):
        return pd.DataFrame(columns=["city_code", "day", "pm25", "level", "source"])
    o = pd.DataFrame(feed["outlook"])
    o["day"] = pd.to_datetime(o["day"]).dt.date
    return o[o["day"] >= today_pkt()]


def when(day) -> str:
    ahead = (day - today_pkt()).days
    if ahead in (0, 1):
        word = t("banner_today" if ahead == 0 else "banner_tomorrow")
        return word[:1].upper() + word[1:]
    return day_label(pd.Timestamp(day))


def render() -> None:
    cities = table("cities")
    names = city_names(cities)
    feed = alerts()

    st.subheader(t("notify_title"))
    st.markdown(t("notify_intro"))

    o = outlook(feed)
    if len(o):
        st.markdown(f"**{t('notify_outlook')}**")
        rows = []
        for code, g in o.sort_values("pm25", ascending=False).groupby("city_code", sort=False):
            cells = " ".join(
                f"<span style='margin-right:.8rem'>{html.escape(when(r.day))}: "
                f"{badge(r.pm25)} {ltr(f'{r.pm25:.0f}')}"
                + (" *" if r.source == "corrected_cams" else "")
                + "</span>"
                for r in g.sort_values("day").itertuples()
            )
            rows.append(
                f"<div style='margin:.35rem 0'><b>{html.escape(names.get(code, code))}</b>"
                f"<br>{cells}</div>"
            )
        st.markdown("".join(rows), unsafe_allow_html=True)
        st.caption(t("notify_star"))

    st.markdown(f"### {t('notify_how')}")
    codes = list(cities["city_code"])
    default = st.session_state.get("city", "LHE")
    code = st.selectbox(
        t("choose_city"),
        codes,
        index=codes.index(default) if default in codes else 0,
        format_func=names.get,
        key="notify_city",
    )
    en_name = cities.set_index("city_code").loc[code, "city_name"]
    city_topic = f"{PREFIX}-{slug(en_name)}"
    st.markdown(t("notify_steps", topic=city_topic, all=PREFIX))
    c1, c2 = st.columns(2)
    c1.link_button(t("notify_open_city", city=names[code]), f"{NTFY}/{city_topic}")
    c2.link_button(t("notify_open_all"), f"{NTFY}/{PREFIX}")
    url = base_url()
    if url:
        st.markdown(t("notify_rss", url=f"{url}/alerts.xml"))
    st.caption(t("notify_note"))
