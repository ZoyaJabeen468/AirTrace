"""Live alerts: what the streaming pipeline (Module 2) sent, clearly marked as test runs."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st
from components import expert_header, stats, write
from loader import has, table
from style import CATEGORIES
from ui import cat_names, city_names, day_label, ltr, message_block, t, ur


def render() -> None:
    expert_header(t("alerts_title"))
    st.warning(t("alerts_note"), icon=":material/science:")
    if not has("alerts_recent"):
        st.info(t("no_alerts"))
        return
    names = city_names(table("cities"))
    a = table("alerts_recent").copy()
    a["created"] = pd.to_datetime(a["alert_created_at"], utc=True, format="ISO8601")
    a["created_pk"] = a["created"].dt.tz_convert("Asia/Karachi")

    stats(
        [
            (t("alerts_n"), f"{len(a)}", None),
            (t("test_runs"), f"{a['run_id'].nunique()}", None),
            (t("median_latency"), ltr(f"{a['latency_s'].median():.1f} s"), t("latency_help")),
            (t("max_latency"), ltr(f"{a['latency_s'].max():.1f} s"), None),
        ]
    )
    hide = st.toggle(t("hide_sim"), value=False)
    if hide:
        a = a[~a["is_simulated_smog"]]
    a = a.sort_values("created", ascending=False).head(40)
    st.caption(t("show_n", n=len(a)))

    levels = cat_names()
    cards = []
    for r in a.itertuples():
        if r.kind == "all_clear":
            tag = (
                "<span class='aq-badge' style='background:#e6f4ee;color:#175c3a'>"
                f"{html.escape(t('all_clear'))}</span>"
            )
        else:
            c = CATEGORIES[int(r.level)]
            tag = (
                f"<span class='aq-badge' style='background:{c[4]};color:{c[5]}'>"
                f"{html.escape(levels[int(r.level)])}</span>"
            )
        sim = (
            f"<span class='aq-prov aq-prov-estimated'>{html.escape(t('simulated'))}</span>"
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
        cards.append(
            f"<div class='aq-card'><div class='aq-lvl-head'>"
            f"<h3>{html.escape(names.get(r.city_code, r.city_code))}</h3>"
            f"<div class='aq-tags' style='margin:0'>{tag}{sim}</div></div>"
            f"<div class='aq-muted'>{meta}</div>{message_block(text)}</div>"
        )
    write(f"<div class='aq-grid'>{''.join(cards)}</div>")
