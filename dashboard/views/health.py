"""Health advice: what each EPA level means, who is at risk, what to do, and which cities
are at that level today. The wording is in health_text.py; this file arranges it."""

from __future__ import annotations

import expert as ex
import pandas as pd
import streamlit as st
from components import rich, write
from dark import SHAPE, esc, title
from health_text import LEVELS, SOURCE, TIPS
from loader import table
from style import CATEGORIES, DARK_LEVELS, level
from ui import cat_names, city_names, day_label, latest_day, t, ur

MASKS, HOME, MEDICAL = range(3)  # places in TIPS
RESCUE = "1122"


def _pick(pair: tuple[str, str]) -> str:
    return pair[1] if ur() else pair[0]


def _range(i: int) -> str:
    lo, hi = CATEGORIES[i][2], CATEGORIES[i][3]
    text = f"{lo:g}+" if i == len(CATEGORIES) - 1 else f"{lo:g}–{hi:g}"
    return f"<bdi dir='ltr'>{text} µg/m³</bdi>"


def _points(pairs: list[tuple[str, str]], cls: str) -> str:
    return f"<ul class='{cls}'>" + "".join(f"<li>{esc(_pick(p))}</li>" for p in pairs) + "</ul>"


def _cities(rows: pd.DataFrame, names: dict[str, str]) -> str:
    """City names in order, each with the sign of where its number comes from."""
    found = sorted(
        (names[r.city_code], SHAPE.get(r.pm25_provenance, "n")) for r in rows.itertuples()
    )
    return "".join(
        f"<span><i class='td-mk {mark}' aria-hidden='true'></i>{esc(name)}</span>"
        for name, mark in found
    )


def step(i: int, here: pd.DataFrame, names: dict[str, str]) -> str:
    """One air level: how many cities are at it, who is at risk and what to do."""
    ground, ink = DARK_LEVELS[i]
    n = len(here)
    word = t("hl_city" if n == 1 else "hl_cities")
    cities = _cities(here, names) if n else esc(t("health_none"))
    return (
        f"<li><div class='rung' style='background:{ground};color:{ink}'><b>{n}</b>"
        f"<span>{esc(word)}</span></div>"
        f"<div class='what'><h3>{esc(cat_names()[i])}</h3><p class='rng'>{_range(i)}</p>"
        f"<p class='k'>{esc(t('health_today'))}</p><p class='hl-at'>{cities}</p></div>"
        f"<div class='who'><p class='k'>{esc(t('health_who'))}</p>"
        f"<p>{esc(_pick(LEVELS[i]['who']))}</p></div>"
        f"<div class='do'><p class='k'>{esc(t('advice'))}</p>"
        f"{_points(LEVELS[i]['do'], 'hl-do')}</div></li>"
    )


def medical_help() -> str:
    """When to get help, and the number to call (the last point) large beside it."""
    name, points = TIPS[MEDICAL]
    call = esc(_pick(points[-1])).replace(RESCUE, f"<b dir='ltr'>{RESCUE}</b>")
    return (
        f"<div class='hl-help'><div><h3><i aria-hidden='true'></i>{esc(_pick(name))}</h3>"
        f"{_points(points[:-1], 'hl-do')}</div><p>{call}</p></div>"
    )


def page_top(updated: str) -> None:
    ex.head(t("health_title"), updated)


def render() -> None:
    write(f"<div class='ex-intro'><p>{rich(_pick(SOURCE))}</p></div>")

    daily = table("city_daily")
    latest = latest_day(daily)
    names = city_names(table("cities"))
    today = daily[daily["local_date"] == latest]
    levels = today["pm25_best_mean"].map(level)

    with st.container(key="hl_levels"):
        title(t("health_levels", day=day_label(latest)))
        signs = (("s", "td_kind_s"), ("m", "kind_mixed"), ("e", "kind_estimated"))
        key = "".join(
            f"<span><i class='td-mk {mark}'></i>{esc(t(word))}</span>" for mark, word in signs
        )
        write(f"<div class='td-key in'>{key}</div>")
        worst_first = range(len(CATEGORIES) - 1, -1, -1)
        steps = "".join(step(i, today[levels == i], names) for i in worst_first)
        write(f"<ol class='hl-steps'>{steps}</ol>")
        if levels.isna().any():  # a city without a number is named, never left out in silence
            missing = _cities(today[levels.isna()].assign(pm25_provenance="unavailable"), names)
            write(f"<p class='hl-at'>{esc(t('no_data'))}: {missing}</p>")

    with st.container(key="hl_tips"):
        title(t("health_tips"))
        lists = "".join(
            f"<div><h3>{esc(_pick(TIPS[k][0]))}</h3>{_points(TIPS[k][1], 'hl-list')}</div>"
            for k in (MASKS, HOME)
        )
        write(f"{medical_help()}<div class='hl-two'>{lists}</div>")
