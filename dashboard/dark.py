"""Small parts shared by the pages in the dark look (Today and My city): titles, colour marks and
the key of the six air levels. The style sheet is in theme_today.py and theme_city.py."""

from __future__ import annotations

import html

from components import rich, write
from style import CATEGORIES, DARK_COLORS, level
from ui import cat_name, cat_names

NONE = "#9db0c2"  # a city without a value
# kind of number -> its mark: filled, half filled, empty, dotted (theme_today.py, .td-mk)
SHAPE = {"measured": "s", "calibrated": "s", "mixed": "m", "estimated": "e", "unavailable": "n"}


def esc(text) -> str:
    return html.escape(str(text))


def colour(pm: float | None) -> str:
    lv = level(pm)
    return NONE if lv is None else DARK_COLORS[lv]


def swatch(pm, cls: str = "td-sq") -> str:
    return f"<i class='{cls}' style='--c:{colour(pm)}' aria-hidden='true'></i>"


def chip(pm) -> str:
    """The air level in words with its colour beside it."""
    return f"<span class='td-lv'>{swatch(pm, 'td-bar')}{esc(cat_name(pm))}</span>"


def title(text: str, sub: str | None = None, anchor: str = "") -> None:
    said = f"<p>{rich(sub)}</p>" if sub else ""
    write(f"<div class='td-title' id='{anchor}'><h2>{esc(text)}</h2>{said}</div>")


def level_range(i: int) -> str:
    c = CATEGORIES[i]
    return f"{c[2]:.0f}+" if i == len(CATEGORIES) - 1 else f"{c[2]:.0f}–{c[3]:.0f}"


def level_key(ranges: bool = True) -> str:
    """The six air levels with their colours, for the map and the charts."""
    return "".join(
        f"<span><i class='td-bar' style='--c:{DARK_COLORS[i]}'></i>{esc(name)}"
        + (f"<bdi dir='ltr'>{level_range(i)}</bdi>" if ranges else "")
        + "</span>"
        for i, name in enumerate(cat_names())
    )
