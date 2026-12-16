"""Words explained: every term on the site in plain language, plus the six air levels."""

from __future__ import annotations

import html

import streamlit as st
from i18n import WORDS
from style import CATEGORIES
from ui import t, ur


def render() -> None:
    st.subheader(t("words_title"))
    st.caption(t("words_intro"))
    for en_term, en_text, ur_term, ur_text in WORDS:
        term, text = (ur_term, ur_text) if ur() else (en_term, en_text)
        st.markdown(f"**{html.escape(term)}**  \n{html.escape(text)}")

    st.markdown(f"**{t('category')}**")
    rows = []
    for name_en, name_ur, lo, hi, bg, fg in CATEGORIES:
        label = name_ur if ur() else name_en
        rng = f"{lo:.0f}+" if hi >= 1000 else f"{lo:.0f}–{hi:.0f}"
        rows.append(
            f"<div style='display:flex;gap:.6rem;align-items:center;margin:.2rem 0'>"
            f"<span style='background:{bg};color:{fg};border-radius:6px;padding:.15rem .6rem;"
            f"min-width:5.5rem;text-align:center'><bdi dir='ltr'>{rng}</bdi></span>"
            f"<span>{html.escape(label)}</span></div>"
        )
    st.markdown("".join(rows), unsafe_allow_html=True)
