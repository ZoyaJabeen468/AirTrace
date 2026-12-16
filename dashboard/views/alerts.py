"""Live alerts: what the streaming pipeline (Module 2) sent, clearly marked as test runs."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st
from loader import has, table
from style import CATEGORIES
from ui import cat_names, city_names, day_label, ltr, message_block, note, t, ur


def render() -> None:
    st.info(t("expert_note"), icon="ℹ️")
    st.subheader(t("alerts_title"))
    note(t("alerts_note"))
    if not has("alerts_recent"):
        st.info(t("no_alerts"))
        return
    names = city_names(table("cities"))
    a = table("alerts_recent").copy()
    a["created"] = pd.to_datetime(a["alert_created_at"], utc=True, format="ISO8601")
    a["created_pk"] = a["created"].dt.tz_convert("Asia/Karachi")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(t("alerts_n"), f"{len(a)}")
    k2.metric(t("test_runs"), f"{a['run_id'].nunique()}")
    k3.metric(t("median_latency"), ltr(f"{a['latency_s'].median():.1f} s"), help=t("latency_help"))
    k4.metric(t("max_latency"), ltr(f"{a['latency_s'].max():.1f} s"), help=t("latency_help"))

    hide = st.toggle(t("hide_sim"), value=False)
    if hide:
        a = a[~a["is_simulated_smog"]]
    a = a.sort_values("created", ascending=False).head(40)
    st.caption(t("show_n", n=len(a)))

    levels = cat_names()
    for r in a.itertuples():
        if r.kind == "all_clear":
            tag = (
                "<span class='aq-badge' style='background:#e6f7ee;color:#191919'>"
                f"✅ {t('all_clear')}</span>"
            )
        else:
            c = CATEGORIES[int(r.level)]
            tag = (
                f"<span class='aq-badge' style='background:{c[4]};color:{c[5]}'>"
                f"{html.escape(levels[int(r.level)])}</span>"
            )
        sim = (
            f" <span class='aq-badge' style='background:#f6f7f9;color:#666666'>"
            f"🧪 {t('simulated')}</span>"
            if r.is_simulated_smog
            else ""
        )
        # each part isolated (<bdi>) so numbers keep their order inside Urdu text
        parts = [
            f"PM2.5 {r.pm25_15min:.0f}",
            f"{day_label(r.created_pk)} {r.created_pk:%H:%M} PKT",
            t("latency_s", s=f"{r.latency_s:.1f}"),
        ]
        meta = " · ".join(f"<bdi>{html.escape(p)}</bdi>" for p in parts)
        text = r.message_ur if ur() else r.message_en
        st.markdown(
            f"<div class='aq-card'><h3>{html.escape(names.get(r.city_code, r.city_code))} "
            f"{tag}{sim}</h3><div class='aq-muted'>{meta}</div>"
            f"{message_block(text)}</div>",
            unsafe_allow_html=True,
        )
