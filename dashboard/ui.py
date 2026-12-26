"""Language and small helpers used by every page (look: theme.py, building blocks:
components.py)."""

from __future__ import annotations

import html

import pandas as pd
import provenance as pv
import streamlit as st
from i18n import BANDS_UR, MONTHS_UR, SEASONS_UR, SOURCES, STR, WEEKDAYS_EN, WEEKDAYS_UR
from style import ADVICE, CATEGORIES, MODEL_NAMES, level
from theme import CSS, CSS_UR
from theme_city import CSS_CITY, CSS_CITY_UR
from theme_expert import CSS_EXPERT, CSS_EXPERT_UR
from theme_pages import CSS_PAGES, CSS_PAGES_UR
from theme_today import CSS_TODAY, CSS_TODAY_UR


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
            f"<span class='aq-badge' style='background:#e4e9ee;color:#14263b'>{t('no_data')}</span>"
        )
    c = CATEGORIES[lv]
    cls = "aq-badge aq-badge-big" if big else "aq-badge"
    name = html.escape(cat_names()[lv])
    return f"<span class='{cls}' style='background:{c[4]};color:{c[5]}'>{name}</span>"


def sticky_choice(name: str, options: list[str], default: str) -> tuple[int, str]:
    """(index, widget key) for a widget whose label changes with the language.

    Streamlit treats a widget with a new label as a new widget, so a translated label would
    reset the choice when the language changes. The choice is kept under its own name and
    the widget gets one key per language; call remember() with the result."""
    choice = st.session_state.get(name, default)
    index = options.index(choice) if choice in options else options.index(default)
    return index, f"{name}__{lang()}"


def remember(name: str, value) -> None:
    st.session_state[name] = value


def prov_label(kind) -> str:
    """'● Sensor measured', '○ Computer estimate'... (symbol + words, never colour alone)."""
    kind = kind if kind in pv.KINDS else "unavailable"
    return f"{pv.SYMBOL[kind]} {t('prov_' + kind)}"


def prov_badge(kind) -> str:
    kind = kind if kind in pv.KINDS else "unavailable"
    style = "sensor" if kind in pv.SENSOR_KINDS else kind
    return f"<span class='aq-prov aq-prov-{style}'>{html.escape(prov_label(kind))}</span>"


def fresh_label(last_obs, now=None) -> str:
    now = now if now is not None else pd.Timestamp.now(tz="UTC")
    return t("fresh_" + pv.freshness(last_obs, now))


def pkt(ts) -> str:
    """A UTC timestamp as Pakistan time, e.g. '20 Dec 14:00'."""
    v = pd.Timestamp(ts)
    v = v.tz_localize("UTC") if v.tzinfo is None else v
    v = v.tz_convert("Asia/Karachi")
    if ur():
        # right-to-left as a whole, the clock time left-to-right inside it; otherwise the month
        # jumps behind the time
        return f"\u2067{v.day} {MONTHS_UR[v.month - 1]} \u2066{v:%H:%M}\u2069\u2069"
    return v.strftime("%d %b %H:%M")


def month_label(ts: pd.Timestamp) -> str:
    return f"{MONTHS_UR[ts.month - 1]} {ts.year}" if ur() else ts.strftime("%B %Y")


def day_label(ts: pd.Timestamp) -> str:
    return f"{ts.day} {MONTHS_UR[ts.month - 1]} {ts.year}" if ur() else ts.strftime("%d %b %Y")


def weekday_label(ts: pd.Timestamp) -> str:
    """The date with its weekday, e.g. 'Fri 25 Dec 2026'."""
    return f"{(WEEKDAYS_UR if ur() else WEEKDAYS_EN)[ts.weekday()]} {day_label(ts)}"


def day_word(day, today) -> str:
    """'Today', 'Tomorrow'... for a date, seen from the reader's `today` in Pakistan; "" for
    any other day. Never from a forecast's lead day: "1 day ahead" of data for the 23rd is
    the 24th, which is today for someone reading on the 24th."""
    ahead = (pd.Timestamp(day).normalize() - pd.Timestamp(today).normalize()).days
    keys = {-1: "day_yesterday", 0: "day_today", 1: "day_tomorrow", 2: "day_after_tomorrow"}
    return t(keys[ahead]) if ahead in keys else ""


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


def apply_theme() -> None:
    st.markdown(CSS + (CSS_UR if ur() else ""), unsafe_allow_html=True)


def apply_dark_theme() -> None:
    """The dark look, on top of the normal one (every page that frame.py lists in `tops`)."""
    urdu = CSS_TODAY_UR + CSS_CITY_UR + CSS_EXPERT_UR + CSS_PAGES_UR if ur() else ""
    st.markdown(CSS_TODAY + CSS_CITY + CSS_EXPERT + CSS_PAGES + urdu, unsafe_allow_html=True)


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


def is_phone() -> bool:
    """A phone browser (from its User-Agent). Used for map zoom and table width; the
    layout itself adapts with CSS, so a narrow desktop window also looks right."""
    try:
        agent = st.context.headers.get("User-Agent", "")
    except Exception:  # not running inside Streamlit (tests)
        return False
    return any(k in agent for k in ("Mobi", "Android", "iPhone"))


def source_label(value) -> str:
    pair = SOURCES.get(value) if isinstance(value, str) else None
    return (pair[1] if ur() else pair[0]) if pair else t("no_data")


COMPASS = [
    ("North", "شمال"), ("North-east", "شمال مشرق"), ("East", "مشرق"), ("South-east", "جنوب مشرق"),
    ("South", "جنوب"), ("South-west", "جنوب مغرب"), ("West", "مغرب"), ("North-west", "شمال مغرب"),
]  # fmt: skip


def compass(deg) -> str:
    """Wind direction in words (8 points) instead of degrees: 314° -> North-west."""
    if deg is None or pd.isna(deg):
        return "–"
    en, urdu = COMPASS[int(((float(deg) % 360) + 22.5) // 45) % 8]
    return urdu if ur() else en
