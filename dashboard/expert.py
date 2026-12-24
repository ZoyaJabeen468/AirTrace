"""Parts shared by the experts' pages in the dark look: title row, key figures, tables that turn
into short blocks on phones, and the marks that say what past tests showed. Style: theme_expert.py.

The marks use the interface's cyan, grey and sand, never an air level colour: filled = clearly
better, ring = no clear difference, dashed ring = too little data, sand ring = clearly worse."""

from __future__ import annotations

import math

import streamlit as st
from components import rich, write
from dark import esc
from ui import ltr, remember, sticky_choice, t, ur

# what past tests showed -> (mark, words)
EVIDENCE = {
    "better_than_persistence": ("b", "ex_g_better"),
    "no_clear_difference": ("u", "ex_g_unclear"),
    "worse_than_persistence": ("w", "ex_g_worse"),
    "insufficient": ("f", "ex_g_few"),
}


def head(title: str, updated: str) -> None:
    write(
        f"<div class='td-head'><h1>{esc(title)}</h1>"
        f"<div><p>{rich(updated)}</p><p>{esc(t('disclaimer'))}</p></div></div>"
    )


def intro(text: str) -> None:
    write(f"<div class='ex-intro'><p>{rich(text)}</p><p>{rich(t('expert_note'))}</p></div>")


def figures(items: list[tuple]) -> None:
    """One band of key figures: (name, value, note or None)."""
    cells = "".join(
        f"<div><div class='k'>{esc(k)}</div><div class='v'>{esc(v)}</div>"
        + (f"<div class='n'>{esc(n)}</div>" if n else "")
        + "</div>"
        for k, v, n in items
    )
    write(f"<div class='td-kpi ex-kpi'>{cells}</div>")


def mark(kind: str) -> str:
    return f"<i class='ex-mk {kind}' aria-hidden='true'></i>"


def group(sign: str, name: str, count: int, sub: str = "") -> str:
    """The heading of one group of rows; `sign` is ready HTML."""
    n = t("ex_city1") if count == 1 else t("ex_cities", n=count)
    said = f"<span>{esc(sub)}</span>" if sub else ""
    return f"<div class='ex-grp'><h3>{sign}{esc(name)}</h3><b>{esc(n)}</b>{said}</div>"


def grid(cols: list[tuple[str, str]], rows: list[list[str]], cls: str = "") -> str:
    """A table of ready HTML cells. `cols`: (heading, kind); kinds: "" words, "n" number, "big" the
    number that matters, "plot" a drawing, "wide" a full line on phones. The first column names the
    row. On phones every row becomes a block, where each value says its own heading."""
    top = "".join(f"<th scope='col' class='{k}'>{h}</th>" for h, k in cols)
    body = ""
    for r in rows:
        body += f"<tr><th scope='row'>{r[0]}</th>"
        for (h, k), c in zip(cols[1:], r[1:], strict=True):
            said = "" if k in ("big", "plot") else f" data-k='{h}'"
            body += f"<td class='{k}'{said}>{c}</td>"
        body += "</tr>"
    return (
        f"<div class='ex-scroll'><table class='ex-t {cls}'><thead><tr>{top}</tr></thead>"
        f"<tbody>{body}</tbody></table></div>"
    )


def signed(v: float, digits: int = 1, unit: str = "") -> str:
    """+4.2 or −4.2 with a real minus sign, in order inside Urdu."""
    text = f"{abs(v):.{digits}f}"
    sign = "" if float(text) == 0 else "+" if v > 0 else "−"
    return ltr(sign + text + unit)


def span(lo: float, hi: float, digits: int = 1) -> str:
    """'+4.2 to +9.1' ('…' in Urdu, where the whole range reads from left to right)."""
    a, b = (signed(v, digits).strip("\u2066\u2069") for v in (lo, hi))
    return ltr(f"{a} … {b}") if ur() else f"{a} to {b}"


class Axis:
    """A percent or µg/m³ line from the lowest to the highest value, always with zero on it."""

    def __init__(self, values, unit: str = "", ticks: int = 5) -> None:
        found = [float(v) for v in values if v is not None and not math.isnan(v)] + [0.0]
        lo, hi = min(found), max(found)
        room = max(hi - lo, 1.0) * 0.05
        self.lo, self.hi, self.unit = lo - room, hi + room, unit
        steps = (1, 2, 5, 10, 20, 25, 40, 50, 100, 200, 500)
        step = next((s for s in steps if (self.hi - self.lo) / s <= ticks), 1000)
        first, last = math.ceil(self.lo / step), math.floor(self.hi / step)
        self.ticks = [i * step for i in range(first, last + 1)]

    def at(self, v: float) -> float:
        return (v - self.lo) / (self.hi - self.lo) * 100

    def head(self) -> str:
        """The numbers of the line, as the heading of its column."""
        marks = ""
        for v in self.ticks:
            at, said = self.at(v), "0" if v == 0 else signed(v, 0, self.unit)
            marks += f"<i style='left:{at:.1f}%'>{said}</i>"
        return f"<span class='ex-ticks'>{marks}</span>"

    def dot(self, value: float, lo, hi, kind: str) -> str:
        """The value as a mark, its range as a line, and the zero line."""
        line = ""
        if lo is not None and not (math.isnan(lo) or math.isnan(hi)):
            a, b = self.at(lo), self.at(hi)
            line = f"<u style='left:{a:.1f}%;width:{b - a:.1f}%'></u>"
        return (
            f"<span class='ex-plot {kind}' aria-hidden='true'>"
            f"<s style='left:{self.at(0):.1f}%'></s>{line}"
            f"<i class='ex-mk {kind}' style='left:{self.at(value):.1f}%'></i></span>"
        )

    def bar(self, value: float) -> str:
        """A bar from zero to the value."""
        a, b = sorted((self.at(0), self.at(value)))
        side = "lo" if value < 0 else "hi"
        return (
            f"<span class='ex-plot' aria-hidden='true'><em class='{side}' "
            f"style='left:{a:.1f}%;width:{b - a:.1f}%'></em>"
            f"<s style='left:{self.at(0):.1f}%'></s></span>"
        )


def share(value, top: float = 100.0, cls: str = "") -> str:
    """A thin bar of 0 to `top`; the number always stands beside it."""
    if value is None or math.isnan(value):
        return ""
    width = min(max(value / top, 0), 1) * 100
    return (
        f"<span class='ex-bar {cls}' aria-hidden='true'><i style='width:{width:.1f}%'></i></span>"
    )


def pick(label: str, name: str, options: list, words, default=None):
    """Joined buttons for a few choices. The choice survives a language switch."""
    index, key = sticky_choice(name, options, options[0] if default is None else default)
    choice = st.radio(
        label, options, index=index, horizontal=True, format_func=words, key=key,
        label_visibility="collapsed",
    )  # fmt: skip
    remember(name, choice)
    return choice


def full_table(name: str):
    """The complete table behind a section: closed at first; sort, search and download inside."""
    return st.expander(f"{t('ex_open')}: {name}")
