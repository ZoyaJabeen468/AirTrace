"""Test alerts (experts): what the streaming pipeline (Module 2) sent, clearly marked as tests."""

from __future__ import annotations

import expert as ex
import pandas as pd
import streamlit as st
from components import write
from dark import esc, swatch
from loader import has, table
from style import CATEGORIES
from ui import cat_names, city_names, day_label, ltr, message_block, t, ur


def page_top(updated: str) -> None:
    ex.head(t("alerts_title"), updated)


def alert_block(r, name: str, levels: list[str]) -> str:
    """One message as it was sent, with its level, time and how long it took to arrive."""
    if r.kind == "all_clear":
        level = f"<span class='td-lv'>{ex.mark('b')}{esc(t('all_clear'))}</span>"
    else:
        i = int(r.level)
        level = f"<span class='td-lv'>{swatch(CATEGORIES[i][2], 'td-bar')}{esc(levels[i])}</span>"
    sim = f"<span class='sim'>{esc(t('simulated'))}</span>" if r.is_simulated_smog else ""
    # each part isolated (<bdi>) so numbers keep their order inside Urdu text
    parts = [
        f"PM2.5 {r.pm25_15min:.0f}",
        f"{day_label(r.created_pk)} {r.created_pk:%H:%M} PKT",
        t("latency_s", s=f"{r.latency_s:.1f}"),
    ]
    meta = " · ".join(f"<bdi>{esc(p)}</bdi>" for p in parts)
    # line breaks as codes: an empty line would end the HTML block in Markdown
    text = message_block(r.message_ur if ur() else r.message_en).replace("\n", "&#10;")
    return (
        f"<article><div class='top'><h3>{esc(name)}</h3>{level}{sim}</div>"
        f"<p class='when'>{meta}</p>{text}</article>"
    )


def render() -> None:
    with st.container(key="ex_warn"):
        st.warning(t("alerts_note"), icon=":material/science:")
    write(f"<div class='ex-intro'><p>{ex.rich(t('expert_note'))}</p></div>")
    if not has("alerts_recent"):
        with st.container(key="ex_list"):
            st.info(t("no_alerts"))
        return
    names = city_names(table("cities"))
    a = table("alerts_recent").copy()
    a["created"] = pd.to_datetime(a["alert_created_at"], utc=True, format="ISO8601")
    a["created_pk"] = a["created"].dt.tz_convert("Asia/Karachi")
    ex.figures(
        [
            (t("alerts_n"), f"{len(a)}", None),
            (t("test_runs"), f"{a['run_id'].nunique()}", None),
            (t("median_latency"), ltr(f"{a['latency_s'].median():.1f} s"), t("latency_help")),
            (t("max_latency"), ltr(f"{a['latency_s'].max():.1f} s"), None),
        ]
    )
    with st.container(key="ex_list"):
        if st.toggle(t("hide_sim"), value=False):
            a = a[~a["is_simulated_smog"]]
        a = a.sort_values("created", ascending=False).head(40)
        st.caption(t("show_n", n=len(a)))
        levels = cat_names()
        blocks = [alert_block(r, names.get(r.city_code, r.city_code), levels)
                  for r in a.itertuples()]  # fmt: skip
        write(f"<div class='ex-msgs'>{''.join(blocks)}</div>")
