"""Building blocks shared by every page (the look itself is in theme.py).

Three kinds of number must never look alike: measured by sensors (solid chip), a computer
estimate (dashed chip) and our forecast (teal card that says it is a prediction)."""

from __future__ import annotations

import html
import json
import re

import altair as alt
import nav
import streamlit as st
from i18n import MONTHS_UR
from style import CATEGORIES, chart_theme, level
from ui import badge, cat_names, ltr, pm_fmt, prov_badge, remember, sticky_choice, t, ur

# around every chart; per side, because Streamlit cannot read a single number here
PADDING = {"left": 14, "top": 14, "right": 14, "bottom": 10}


MONTHS_EN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def rich(text: str) -> str:
    """Our own translated text for an HTML block: escaped, with **bold** kept."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text, quote=False))


def write(block: str) -> None:
    st.markdown(block, unsafe_allow_html=True)


def page_header(title: str, intro: str | None = None) -> None:
    sub = f"<p>{rich(intro)}</p>" if intro else ""
    write(f"<div class='aq-page'><h1>{html.escape(title)}</h1>{sub}</div>")


def section(title: str, sub: str | None = None) -> None:
    st.subheader(title, anchor=False)
    if sub:
        write(f"<p class='aq-sub'>{rich(sub)}</p>")


def expert_header(title: str, intro: str | None = None) -> None:
    """Page header for the experts' pages, with the way back to the everyday ones."""
    page_header(title, intro)
    write(f"<div class='aq-note'>{rich(t('expert_note'))}</div>")


def html_table(head: list[str], rows: list[list[str]], cls: str = "") -> str:
    """A small table of ready HTML cells (for long or sortable data use st.dataframe)."""
    top = "".join(f"<th>{html.escape(h)}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return (
        f"<div class='aq-scroll'><table class='aq-table {cls}'><tr>{top}</tr>{body}</table></div>"
    )


def stats(items: list[tuple]) -> None:
    """A row of number tiles: (label, value, note or None). Values may be HTML-safe text."""
    cells = "".join(
        f"<div><div class='k'>{html.escape(k)}</div><div class='v'>{html.escape(str(v))}</div>"
        + (f"<div class='n'>{html.escape(n)}</div>" if n else "")
        + "</div>"
        for k, v, n in items
    )
    write(f"<div class='aq-stats'>{cells}</div>")


def facts(rows: list[tuple[str, str]]) -> str:
    inner = "".join(
        f"<div><span>{html.escape(k)}</span><span>{html.escape(str(v))}</span></div>"
        for k, v in rows
    )
    return f"<div class='aq-facts'>{inner}</div>"


def scale(pm: float | None) -> str:
    """The six air levels as one bar with a mark at this value (levels are drawn equally
    wide, so the numbers under the bar say where each one starts)."""
    lv = level(pm)
    mark = ""
    if lv is not None:
        lo = CATEGORIES[lv][2]
        hi = CATEGORIES[lv + 1][2] if lv + 1 < len(CATEGORIES) else 400.0
        part = min(max((pm - lo) / (hi - lo), 0.03), 0.97)
        mark = f"<span class='mark' style='left:{(lv + part) / len(CATEGORIES) * 100:.1f}%'></span>"
    bars = "".join(f"<i style='background:{c[4]}'></i>" for c in CATEGORIES)
    ends = "".join(f"<span>{c[2]:.0f}</span>" for c in CATEGORIES)
    return (
        f"<div class='aq-scale' aria-hidden='true'><div class='bar'>{bars}{mark}</div>"
        f"<div class='ends'>{ends}</div></div>"
    )


def legend(kinds: bool = True) -> None:
    """What the colours (and, on the map, filled and empty circles) mean."""
    names = cat_names()
    parts = []
    for i, c in enumerate(CATEGORIES):
        rng = f"{c[2]:.0f}+" if i == len(CATEGORIES) - 1 else f"{c[2]:.0f}–{c[3]:.0f}"
        parts.append(
            f"<span><i class='aq-dot' style='background:{c[4]}'></i>{html.escape(names[i])}"
            f"<bdi class='rng' dir='ltr'>{rng}</bdi></span>"
        )
    write(f"<div class='aq-legend'>{''.join(parts)}</div>")
    if kinds:
        keys = [("", "kind_sensor"), ("mixed", "kind_mixed"), ("est", "kind_estimated")]
        marks = "".join(
            f"<span><i class='aq-key {cls}'></i>{html.escape(t(key))}</span>" for cls, key in keys
        )
        write(f"<div class='aq-legend'>{marks}</div>")


def time_axis(days: int, **kw) -> alt.Axis:
    """Dates on a chart as day and month (month and year for long periods), in the reader's
    language."""
    months = json.dumps(MONTHS_UR if ur() else MONTHS_EN, ensure_ascii=False)
    day = "toDate(datum.value)"
    first = f"date({day})" if days <= 366 else ""
    last = "" if days <= 366 else f" + ' ' + year({day})"
    expr = " + ' ' + ".join(x for x in (first, f"{months}[month({day})]") if x) + last
    return alt.Axis(labelExpr=expr, labelAngle=0, labelOverlap=True, labelSeparation=12, **kw)


def chart(c: alt.Chart) -> None:
    """Every chart the same way: our own axes, fonts and legends, full width."""
    c = chart_theme(c).properties(padding=PADDING)
    st.altair_chart(c, width="stretch", theme=None)


def meter(value: float, colour: str) -> str:
    """A 0 to 100 bar (smoke risk). The number always stands next to it in words."""
    width = min(max(value, 0), 100)
    return (
        f"<div class='aq-meter' aria-hidden='true'>"
        f"<i style='width:{width:.0f}%;background:{colour}'></i></div>"
    )


def period_picker(name: str, options: list[int], default: int) -> int:
    """How many days a chart shows. The choice survives a language switch."""
    index, key = sticky_choice(name, options, default)
    days = st.segmented_control(
        t("period"),
        options,
        default=options[index],
        format_func=lambda d: t("days_n", n=d),
        key=key,
        label_visibility="collapsed",
    )
    days = days or default  # pressing the chosen button again clears it
    remember(name, days)
    return days


def forecast_tag() -> str:
    return f"<span class='aq-prov aq-prov-forecast'>{html.escape(t('tag_forecast'))}</span>"


def range_bar(value: float, lo: float, hi: float, top: float) -> str:
    """Where the forecast sits inside its range from past tests (0 to `top`)."""
    parts = (("", lo), ("in", value - lo), ("mark", None), ("in", hi - value), ("", top - hi))
    inner = "".join(
        "<u></u>" if name == "mark" else f"<i class='{name}' style='flex:{max(size, 0):.0f}'></i>"
        for name, size in parts
    )
    return f"<div class='aq-range' aria-hidden='true'>{inner}</div>"


def city_row(key: str, code: str, no: int, name: str, sub: str, pm: float) -> None:
    """One city as a row. The whole row opens the city's page."""
    with st.container(key=f"row_{key}_{code}"):
        write(
            f"<div class='aq-row'><span class='no'>{no}</span>"
            f"<span class='who'><b>{html.escape(name)}</b><div>{html.escape(sub)}</div></span>"
            f"<span class='lvl'>{badge(pm)}</span><span class='pm'>{pm_fmt(pm)}</span></div>"
        )
        if st.button(t("open_city_of", city=name), key=f"go_{key}_{code}", type="tertiary"):
            nav.go("city", city=code)


__all__ = [
    "badge", "chart", "city_row", "expert_header", "facts", "forecast_tag", "html_table",
    "legend", "ltr", "meter", "page_header",
    "period_picker", "prov_badge", "range_bar", "rich", "scale", "section", "stats",
    "time_axis", "write",
]  # fmt: skip
