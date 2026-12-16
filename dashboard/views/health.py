"""Health advice: what each EPA level means, who is at risk, what to do, and which cities
are at that level today."""

from __future__ import annotations

import html

import streamlit as st
from health_text import LEVELS, SOURCE, TIPS
from loader import table
from style import CATEGORIES
from ui import cat_names, city_names, day_label, latest_day, note, t, ur


def _pick(pair: tuple[str, str]) -> str:
    return pair[1] if ur() else pair[0]


def _range(i: int) -> str:
    lo, hi = CATEGORIES[i][2], CATEGORIES[i][3]
    text = f"{lo:g}+" if i == len(CATEGORIES) - 1 else f"{lo:g}–{hi:g}"
    return f"<bdi dir='ltr'>{text} µg/m³</bdi>"


def render() -> None:
    st.subheader(t("health_title"))
    note(_pick(SOURCE))

    daily = table("city_daily")
    latest = latest_day(daily)
    names = city_names(table("cities"))
    today = daily[daily["local_date"] == latest]
    levels = cat_names()

    st.markdown(f"#### {t('health_levels', day=day_label(latest))}")
    for i in range(len(CATEGORIES) - 1, -1, -1):  # worst first
        c = CATEGORIES[i]
        hi = CATEGORIES[i + 1][2] if i + 1 < len(CATEGORIES) else float("inf")
        here = today[(today["pm25_best_mean"] >= c[2]) & (today["pm25_best_mean"] < hi)]
        cities = (
            "، ".join(sorted(names[x] for x in here["city_code"]))
            if ur()
            else ", ".join(sorted(names[x] for x in here["city_code"]))
        )
        points = "".join(f"<li>{html.escape(_pick(p))}</li>" for p in LEVELS[i]["do"])
        today_line = (
            f"<div class='aq-muted'><b>{t('health_today')}:</b> "
            f"{html.escape(cities) if cities else t('health_none')}</div>"
        )
        st.markdown(
            f"<div class='aq-card' style='border-inline-start:6px solid {c[4]}'>"
            f"<h3><span class='aq-badge' style='background:{c[4]};color:{c[5]}'>"
            f"{html.escape(levels[i])}</span> <span class='aq-muted'>{_range(i)}</span></h3>"
            f"<div><b>{t('health_who')}:</b> {html.escape(_pick(LEVELS[i]['who']))}</div>"
            f"<div style='margin-top:.3rem'><b>{t('health_do')}:</b><ul class='aq-list'>"
            f"{points}</ul></div>{today_line}</div>",
            unsafe_allow_html=True,
        )

    st.markdown(f"#### {t('health_tips')}")
    cols = st.columns(len(TIPS))
    for col, (title, points) in zip(cols, TIPS, strict=True):
        items = "".join(f"<li>{html.escape(_pick(p))}</li>" for p in points)
        col.markdown(
            f"<div class='aq-card'><h3>{html.escape(_pick(title))}</h3>"
            f"<ul class='aq-list'>{items}</ul></div>",
            unsafe_allow_html=True,
        )
