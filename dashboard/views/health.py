"""Health advice: what each EPA level means, who is at risk, what to do, and which cities
are at that level today."""

from __future__ import annotations

import html

from components import page_header, section, write
from health_text import LEVELS, SOURCE, TIPS
from loader import table
from style import CATEGORIES
from ui import cat_names, city_names, day_label, latest_day, t, ur


def _pick(pair: tuple[str, str]) -> str:
    return pair[1] if ur() else pair[0]


def _range(i: int) -> str:
    lo, hi = CATEGORIES[i][2], CATEGORIES[i][3]
    text = f"{lo:g}+" if i == len(CATEGORIES) - 1 else f"{lo:g}–{hi:g}"
    return f"<bdi dir='ltr'>{text} µg/m³</bdi>"


def render() -> None:
    page_header(t("health_title"), _pick(SOURCE))

    daily = table("city_daily")
    latest = latest_day(daily)
    names = city_names(table("cities"))
    today = daily[daily["local_date"] == latest]
    levels = cat_names()

    section(t("health_levels", day=day_label(latest)))
    cards = []
    for i in range(len(CATEGORIES) - 1, -1, -1):  # worst first
        c = CATEGORIES[i]
        hi = CATEGORIES[i + 1][2] if i + 1 < len(CATEGORIES) else float("inf")
        here = today[(today["pm25_best_mean"] >= c[2]) & (today["pm25_best_mean"] < hi)]
        cities = (
            "، ".join(sorted(names[x] for x in here["city_code"]))
            if ur()
            else ", ".join(sorted(names[x] for x in here["city_code"]))
        )
        points = "".join(f"<li>{html.escape(_pick(p))}</li>" for p in LEVELS[i]["do"])
        # the badge names the level; the line at the top of the card repeats its colour
        cards.append(
            f"<div class='aq-card' style='border-top:4px solid {c[4]}'>"
            f"<div class='aq-lvl-head'><span class='aq-badge aq-badge-big' "
            f"style='background:{c[4]};color:{c[5]}'>{html.escape(levels[i])}</span>"
            f"<span class='aq-muted'>{_range(i)}</span></div>"
            f"<div class='aq-muted'><b>{html.escape(t('health_today'))}:</b> "
            f"{html.escape(cities) if cities else html.escape(t('health_none'))}</div>"
            f"<div class='aq-do'><b>{html.escape(t('health_who'))}:</b> "
            f"{html.escape(_pick(LEVELS[i]['who']))}</div>"
            f"<ul class='aq-list'>{points}</ul></div>"
        )
    write(f"<div class='aq-grid'>{''.join(cards)}</div>")

    section(t("health_tips"))
    tips = "".join(
        f"<div class='aq-card'><h3>{html.escape(_pick(title))}</h3><ul class='aq-list'>"
        + "".join(f"<li>{html.escape(_pick(p))}</li>" for p in points)
        + "</ul></div>"
        for title, points in TIPS
    )
    write(f"<div class='aq-grid three'>{tips}</div>")
