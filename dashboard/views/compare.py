"""Compare up to 4 cities: daily PM2.5, days at each air level and a short summary table."""

from __future__ import annotations

import expert as ex
import pandas as pd
import provenance as pv
import streamlit as st
from components import chart, period_picker, rich, write
from dark import esc, level_key, swatch, title
from loader import table
from style import CATEGORIES, DARK_LEVELS, SERIES, level
from ui import (
    cat_names,
    city_names,
    day_label,
    is_phone,
    lang,
    latest_day,
    pm_fmt,
    t,
    ur,
)

from views.charts import compare_lines

MOST = 4  # cities at once
PERIODS = [30, 90, 180, 365, 730]
# one city over the whole period (provenance.period_kind) -> sign, words, pattern of its line
KINDS = {
    "sensor": ("s", "●", "td_kind_s", ""),
    "mixed": ("m", "◐", "kind_mixed", "2 4"),
    "estimated": ("e", "○", "kind_estimated", "9 5"),
    "unavailable": ("n", "–", "no_data", "1 4"),
}


def stable_colours(selected: list[str]) -> dict[str, str]:
    """Colour follows the city, not its position: removing one city never repaints others."""
    slots: dict[str, int] = st.session_state.setdefault("compare_slots", {})
    for code in list(slots):
        if code not in selected:
            del slots[code]
    for code in selected:
        if code not in slots:
            slots[code] = min(set(range(len(SERIES))) - set(slots.values()))
    return {code: SERIES[slots[code]] for code in selected}


def _add(key: str) -> None:
    code, now = st.session_state[key], st.session_state["compare_cities"]
    if code and code not in now and len(now) < MOST:
        st.session_state["compare_cities"] = [*now, code]
    st.session_state[key] = None  # the list is for adding: ready for the next city


def _drop(code: str) -> None:
    now = st.session_state["compare_cities"]
    st.session_state["compare_cities"] = [c for c in now if c != code]


def controls(selected: list[str], names: dict[str, str]) -> int:
    """The list to add a city from and the period; returns the days to show."""
    with st.container(key="ex_cmp_bar", horizontal=True):
        full, key = len(selected) >= MOST, f"cmp_add__{lang()}"
        st.selectbox(
            t("compare_pick"),
            sorted((c for c in names if c not in selected), key=names.get),
            index=None,
            format_func=names.get,
            placeholder=t("cmp_full" if full else "cmp_add"),
            disabled=full,
            key=key,
            on_change=_add,
            args=(key,),
        )
        with st.container(key="cy_period", width="content"):  # joined buttons, as on My city
            write(f"<p class='cmp-k'>{esc(t('period'))}</p>")
            return period_picker("compare_period", PERIODS, 90)


def chips(cities: list[dict]) -> None:
    """The chosen cities: line, source sign, the newest day's value and a button to remove."""
    with st.container(key="cmp_chips", horizontal=True):
        for c in cities:
            sign, _, said, dash = KINDS[c["kind"]]
            with st.container(key=f"cmp_chip_{c['code']}", horizontal=True):
                write(
                    "<div class='cmp-chip'><svg aria-hidden='true' width='30' height='10'>"
                    f"<path d='M1 5H29' stroke='{c['colour']}' stroke-width='3' "
                    f"stroke-dasharray='{dash}'></path></svg><div><p>{esc(c['short'])}"
                    f"<i class='td-mk {sign}' role='img' aria-label='{esc(t(said))}' "
                    f"title='{esc(t(said))}'></i></p>"
                    f"<p class='v'>{pm_fmt(c['now'])}{swatch(c['now'])}</p></div></div>"
                )
                st.button(
                    t("cmp_drop", city=c["short"]),
                    key=f"cmp_drop_{c['code']}",
                    on_click=_drop,
                    args=(c["code"],),
                )


def level_bar(pm: pd.Series) -> str:
    """One city's days at each air level as a bar. Counts too narrow for it are said below."""
    names, found = cat_names(), pm.map(level).dropna().astype(int).value_counts()
    total, parts, small, said = int(found.sum()), "", [], []
    for i, (ground, ink) in enumerate(DARK_LEVELS):
        n = int(found.get(i, 0))
        if not n:
            continue
        words = f"{names[i]}: {t('days_1') if n == 1 else t('days_n', n=n)}"
        said.append(words)
        wide = n / total > 0.055
        if not wide:
            small.append(words)
        parts += (
            f"<span title='{esc(words)}' style='flex:{n} 1 0;background:{ground};color:{ink}'>"
            f"{n if wide else ''}</span>"
        )
    if not total:
        return esc(t("no_data"))
    comma = "، " if ur() else ", "
    rest = f"<p class='cmp-rest'>{esc(comma.join(small))}</p>" if small else ""
    return (
        f"<div class='cmp-bar' role='img' aria-label='{esc(comma.join(said))}'>{parts}</div>{rest}"
    )


def summary(cities: list[dict], d: pd.DataFrame) -> str:
    rows = []
    for c in cities:
        g = d[d["code"] == c["code"]]
        pm = g["pm"]
        sensor = int(g["pm25_provenance"].isin(pv.SENSOR_KINDS).sum())
        rows.append(
            [
                f"<span class='cmp-c'><i style='background:{c['colour']}'></i>"
                f"{esc(c['short'])}</span>",
                f"<span class='cmp-avg'>{esc(t('mean'))}</span>{pm_fmt(pm.mean())}",
                f"<b>{pm_fmt(pm.max())}</b>",
                f"<b>{int((pm >= CATEGORIES[3][2]).sum())}</b>",
                esc(t("n_of_m", n=sensor, m=int(pm.count()))),
                level_bar(pm),
            ]
        )
    cols = [("city", ""), ("mean", "big"), ("worst_day", "n"), ("days_unhealthy", "n"),
            ("sensor_days", "n"), ("compare_days", "plot")]  # fmt: skip
    return ex.grid([(esc(t(k)), kind) for k, kind in cols], rows, "ex-cmp")


def page_top(updated: str) -> None:
    ex.head(t("page_compare"), updated)


def render() -> None:
    write(f"<div class='ex-intro'><p>{rich(t('cmp_intro'))}</p></div>")
    daily = table("city_daily")
    names = city_names(table("cities"))
    latest = latest_day(daily)
    # kept under a name of ours, so the choice survives a language switch and other pages
    selected = st.session_state.setdefault("compare_cities", ["LHE", "KHI", "ISB", "PEW"])
    selected = [c for c in selected if c in names]
    colours = stable_colours(selected)
    days = controls(selected, names)
    if not selected:
        with st.container(key="ex_cmp_trend"):
            write(f"<p class='ex-said'>{esc(t('compare_need'))}</p>")
        return

    start = latest - pd.Timedelta(days=days - 1)
    points, cities = [], []
    for code in selected:
        mine = daily[
            (daily["city_code"] == code)
            & (daily["local_date"] >= start)
            & (daily["local_date"] <= latest)
        ]
        # every calendar day; a day without data stays empty
        p = pv.trend_points(mine, start, latest).assign(code=code)
        p = p.rename(columns={"pm25_best_mean": "pm"})
        points.append(p)
        kind = pv.period_kind(mine)
        cities.append(
            {"code": code, "short": names[code], "name": f"{names[code]} {KINDS[kind][1]}",
             "colour": colours[code], "kind": kind, "now": p["pm"].iloc[-1]}
        )  # fmt: skip
    d = pd.concat(points, ignore_index=True)

    with st.container(key="ex_cmp_trend"):
        write(
            f"<div class='td-title cmp-t'><h2>{esc(t('compare_trend'))}</h2>"
            f"<span class='on'>{esc(day_label(latest))}</span></div>"
        )
        chips(cities)
        write(f"<p class='cmp-k'>{esc(t('pm25_axis'))}</p>")
        chart(compare_lines(d, cities, is_phone()), dark=True)
        there = {c["kind"] for c in cities}
        signs = "".join(
            f"<span><i class='td-mk {sign}'></i>{esc(t(said))}</span>"
            for kind, (sign, _, said, _) in KINDS.items()
            if kind in there
        )
        write(f"<div class='td-key in'>{signs}</div>")
        if any(c["kind"] != "sensor" for c in cities):
            st.caption(t("compare_note"))

    with st.container(key="ex_cmp_short"):
        title(t("compare_table"), t("cmp_units"))
        write(summary(cities, d))
        write(f"<div class='td-key in'><div>{level_key()}</div></div>")
