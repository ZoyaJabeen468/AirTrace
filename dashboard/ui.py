"""Language, theme and small helpers used by every page."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st
from i18n import BANDS_UR, MONTHS_UR, SEASONS_UR, STR
from style import ADVICE, CATEGORIES, MODEL_NAMES, level


def lang() -> str:
    return st.session_state.get("lang", "en")


def ur() -> bool:
    return lang() == "ur"


def t(key: str, **kw) -> str:
    en, urdu = STR[key]
    s = urdu if ur() else en
    return s.format(**kw) if kw else s


def cat_names() -> list[str]:
    return [c[1] if ur() else c[0] for c in CATEGORIES]


def cat_name(pm: float | None) -> str:
    lv = level(pm)
    return t("no_data") if lv is None else cat_names()[lv]


def advice(pm: float | None) -> str:
    lv = level(pm)
    return "" if lv is None else ADVICE[lv][1 if ur() else 0]


def model_name(model: str) -> str:
    return MODEL_NAMES[model][1 if ur() else 0]


def badge(pm: float | None, big: bool = False) -> str:
    """A pill in the EPA colour that also says the category in words."""
    lv = level(pm)
    if lv is None:
        return (
            f"<span class='aq-badge' style='background:#e6e8eb;color:#191919'>{t('no_data')}</span>"
        )
    c = CATEGORIES[lv]
    cls = "aq-badge aq-badge-big" if big else "aq-badge"
    name = html.escape(cat_names()[lv])
    return f"<span class='{cls}' style='background:{c[4]};color:{c[5]}'>{name}</span>"


def month_label(ts: pd.Timestamp) -> str:
    return f"{MONTHS_UR[ts.month - 1]} {ts.year}" if ur() else ts.strftime("%B %Y")


def day_label(ts: pd.Timestamp) -> str:
    return f"{ts.day} {MONTHS_UR[ts.month - 1]} {ts.year}" if ur() else ts.strftime("%d %b %Y")


def city_names(cities: pd.DataFrame) -> dict[str, str]:
    col = "city_name_ur" if ur() else "city_name"
    return dict(zip(cities["city_code"], cities[col], strict=True))


def latest_day(daily: pd.DataFrame) -> pd.Timestamp:
    """The newest day that is complete (20+ hours) for at least 80 % of the cities."""
    full = daily[daily["hours_with_pm25"] >= 20]
    per_day = full.groupby("local_date")["city_code"].nunique()
    return per_day[per_day >= per_day.max() * 0.8].index.max()


def note(text_md: str) -> None:
    st.markdown(f"<div class='aq-note'>\n\n{text_md}\n\n</div>", unsafe_allow_html=True)


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600&display=swap');
.block-container {padding-top: 2.2rem; max-width: 1280px;}
.aq-hero {padding: 0 0 .4rem 0;}
.aq-hero h1 {font-size: 1.9rem; font-weight: 700; color: #191919; margin: 0; padding: 0;}
.aq-hero p {color: #666666; font-size: .9rem; margin: .25rem 0 0 0;}
div[data-testid="stMetric"] {
  background: #ffffff; border: 1px solid #e6e8eb; border-radius: 12px; padding: 14px 16px;
}
div[data-testid="stMetricLabel"] p {color: #666666;}
.aq-badge {
  display: inline-block; padding: 2px 10px; border-radius: 999px; font-weight: 600;
  font-size: .85rem; line-height: 1.6; white-space: nowrap;
}
.aq-badge-big {font-size: 1.05rem; padding: 4px 14px;}
.aq-card {
  background: #ffffff; border: 1px solid #e6e8eb; border-radius: 12px; padding: 16px 18px;
  margin-bottom: 12px;
}
.aq-card h3 {margin: 0 0 .3rem 0; font-size: 1.15rem;}
.aq-big {font-size: 2.6rem; font-weight: 700; color: #191919; line-height: 1.1;}
.aq-unit {font-size: .95rem; color: #666666; font-weight: 400;}
.aq-muted {color: #666666; font-size: .9rem;}
.aq-msg {white-space: pre-wrap; font-size: .95rem; color: #191919; margin-top: .5rem;}
.aq-note {
  background: #f6f7f9; border-left: 4px solid #257de0; border-radius: 8px;
  padding: 4px 14px; color: #333333; margin: .3rem 0 1rem 0;
}
h2, h3 {color: #191919;}
</style>
"""

CSS_UR = """
<style>
.stApp :is(h1, h2, h3, p, li, label, .aq-badge, .aq-msg, .aq-muted,
  [data-testid="stMetricLabel"], [data-testid="stCaptionContainer"]) {
  font-family: 'Noto Nastaliq Urdu', 'Source Sans Pro', sans-serif;
}
.aq-hero, .aq-card, .aq-note, [data-testid="stMarkdownContainer"],
[data-testid="stCaptionContainer"], [data-testid="stHeading"], [data-testid="stMetric"],
[data-testid="stWidgetLabel"] {direction: rtl; text-align: right;}
[data-testid="stMarkdownContainer"] p, .aq-msg, .aq-hero p {line-height: 2.2;}
.aq-hero h1 {line-height: 2;}
.aq-badge {line-height: 2.3; padding: 0 12px 2px 12px;}
.aq-badge-big {line-height: 2.4;}
.aq-note {border-left: none; border-right: 4px solid #257de0;}
</style>
"""


def apply_theme() -> None:
    st.markdown(CSS + (CSS_UR if ur() else ""), unsafe_allow_html=True)


def message_block(text: str) -> str:
    return f"<div class='aq-msg'>{html.escape(text)}</div>"


def pm_fmt(pm: float | None) -> str:
    return "–" if pm is None or pd.isna(pm) else f"{pm:.0f}"


def ltr(text: str) -> str:
    """Keep a number with its unit in order inside Urdu (Unicode left-to-right isolate)."""
    return f"\u2066{text}\u2069" if ur() else text


def band(value: str) -> str:
    return BANDS_UR.get(value, value) if ur() else value


def season(value: str) -> str:
    return SEASONS_UR.get(value, value) if ur() else value
