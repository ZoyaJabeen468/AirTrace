"""Words explained: the six air levels, then every term on the site in plain language, in three
groups. The wording is WORDS in i18n.py; this file arranges it and adds small drawings."""

from __future__ import annotations

import re

import expert as ex
import streamlit as st
from components import rich, write
from dark import esc, level_range, title
from i18n import WORDS
from provenance import DELAYED_H, FRESH_H, UNAVAILABLE_H
from style import DARK_COLORS
from ui import cat_names, t, ur

# the English terms of each group, in reading order (tests: every term is in exactly one)
GROUPS = [
    ("wd_numbers", ("PM2.5", "µg/m³", "Air level", "Safe limit", "Our number")),
    (
        "td_from",
        (
            "Official monitor",
            "Air sensors",
            "Computer estimate (CAMS)",
            "Measured, calibrated, estimated",
            "Fresh, delayed, old",
        ),
    ),
    ("wd_rest", ("Forecast", "Smoke risk", "Pakistan time")),
]
TERMS = {
    en: (i, en, en_text, urdu, ur_text) for i, (en, en_text, urdu, ur_text) in enumerate(WORDS)
}
SIGNS = {"●": "s", "◐": "m", "○": "e"}  # signs in the wording -> the drawn source signs


def term(en: str) -> str:
    return TERMS[en][3 if ur() else 1]


def said(en: str) -> str:
    """The explanation; one that lists the source signs becomes a list with those signs."""
    text = TERMS[en][4 if ur() else 2]
    parts = [p.strip() for p in re.split(r"(?=[●◐○])", text) if p.strip()]
    if len(parts) == 1:
        return f"<p>{esc(text)}</p>"
    return "<ul>{}</ul>".format(
        "".join(
            f"<li><i class='td-mk {SIGNS[p[0]]}' aria-hidden='true'></i>"
            f"<span>{esc(p[1:].strip())}</span></li>"
            for p in parts
        )
    )


# ---------------------------------------------------------------- drawings: they repeat the text


def hair() -> str:
    """A hair and a speck of PM2.5 to the same scale: 150 and 5 wide, 30 times."""
    return (
        "<div class='wd-hair'><svg aria-hidden='true' viewBox='0 0 176 152' width='176' "
        "height='152'><circle cx='76' cy='76' r='75'></circle>"
        "<circle class='dot' cx='170' cy='76' r='2.5'></circle></svg>"
        f"<p>{esc(t('wd_hair'))}<br>{esc(t('wd_dot'))}</p></div>"
    )


def limit() -> str:
    six = "<i></i>" * 6
    return (
        "<div class='wd-limit' aria-hidden='true'><p class='one'><i></i><b>15</b></p>"
        f"<p>{six}<b>90</b></p></div>"
    )


def ages() -> str:
    """Fresh, delayed, old and no recent reading, with the ages where one ends."""
    ends = (t("wd_h", n=FRESH_H), t("wd_h", n=DELAYED_H), t("wd_d", n=UNAVAILABLE_H // 24), "")
    cells = "".join(f"<span><i></i>{esc(end)}</span>" for end in ends)
    return f"<div class='wd-ages' aria-hidden='true'>{cells}</div>"


def diamond() -> str:
    return f"<p class='wd-dia'><i class='td-mk p' aria-hidden='true'></i>{esc(t('wd_dia'))}</p>"


DRAWN = {
    "PM2.5": hair,
    "Safe limit": limit,
    "Fresh, delayed, old": ages,
    "Forecast": diamond,
}


# ---------------------------------------------------------------- the page


def levels() -> str:
    steps = "".join(
        f"<li><i style='background:{DARK_COLORS[i]}' aria-hidden='true'></i><b>{esc(name)}</b>"
        f"<bdi dir='ltr'>{level_range(i)}</bdi></li>"
        for i, name in enumerate(cat_names())
    )
    return f"<ol class='wd-six'>{steps}</ol>"


def index() -> str:
    links = "".join(
        f"<li><a href='#word-{TERMS[en][0]}'>{esc(term(en))}</a></li>"
        for _, group in GROUPS
        for en in group
    )
    return f"<h2>{esc(t('words_terms'))}</h2><ul>{links}</ul>"


def entry(en: str) -> str:
    drawing = f"<dd class='pic'>{DRAWN[en]()}</dd>" if en in DRAWN else ""
    return (
        f"<div id='word-{TERMS[en][0]}'><dt>{esc(term(en))}</dt><dd>{said(en)}</dd>{drawing}</div>"
    )


def page_top(updated: str) -> None:
    ex.head(t("words_title"), updated)


def render() -> None:
    write(f"<div class='ex-intro'><p>{rich(t('words_intro'))}</p></div>")
    with st.container(key="ex_wd_levels"):
        title(t("words_levels"), t("words_levels_sub"))
        write(levels())
    write(f"<nav class='wd-index' aria-label='{esc(t('words_terms'))}'>{index()}</nav>")
    for i, (name, group) in enumerate(GROUPS):
        with st.container(key=f"ex_wd_{i}"):
            title(t(name))
            write(f"<dl class='wd-list'>{''.join(entry(en) for en in group)}</dl>")
