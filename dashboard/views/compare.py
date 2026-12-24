"""Compare up to 4 cities: daily PM2.5, days per EPA category and a summary table."""

from __future__ import annotations

import html

import altair as alt
import pandas as pd
import provenance as pv
import streamlit as st
from components import (
    chart,
    html_table,
    legend,
    page_header,
    period_picker,
    section,
    time_axis,
    write,
)
from loader import table
from style import CAT_COLORS, CATEGORIES, INK, SERIES, level
from ui import cat_names, city_names, is_phone, latest_day, pm_fmt, t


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


def label_spots(values: list[float], top: float) -> list[float]:
    """Heights for the names at the line ends, pushed apart so they never overlap."""
    gap, spots = top * 0.075, [0.0] * len(values)
    floor = -gap
    for i in sorted(range(len(values)), key=lambda i: values[i]):
        floor = max(values[i], floor + gap)
        spots[i] = floor
    return spots


def render() -> None:
    cities = table("cities")
    daily = table("city_daily")
    names = city_names(cities)
    latest = latest_day(daily)

    page_header(t("page_compare"), t("cmp_intro"))
    selected = st.multiselect(
        t("compare_pick"),
        list(cities["city_code"]),
        default=["LHE", "KHI", "ISB", "PEW"],
        max_selections=4,
        format_func=names.get,
        key="compare_cities",
    )
    if not selected:
        st.info(t("compare_need"))
        return
    colours = stable_colours(selected)
    section(t("compare_trend"))
    days = period_picker("compare_period", [30, 90, 180, 365, 730], 90)
    d = daily[
        daily["city_code"].isin(selected) & (daily["local_date"] > latest - pd.Timedelta(days=days))
    ].copy()
    # P0-2: each city's name carries its data kind over the period (● sensors, ◐ partly
    # estimated, ○ computer estimate), estimates get dashed lines, missing days stay gaps
    kinds = {c: pv.period_kind(d[d["city_code"] == c]) for c in selected}
    mark = {"sensor": "●", "mixed": "◐", "estimated": "○", "unavailable": "–"}
    names = {c: f"{names[c]} {mark[kinds[c]]}" if c in kinds else n for c, n in names.items()}
    start = latest - pd.Timedelta(days=days - 1)
    full = pd.concat(
        [
            pv.trend_points(d[d["city_code"] == c], start, latest).assign(city_code=c)
            for c in selected
        ]
    )
    d = full.merge(d.drop(columns=["pm25_best_mean", "pm25_provenance"]), how="left",
                   on=["city_code", "local_date"])  # fmt: skip
    d["name"] = d["city_code"].map(names)
    d["dash"] = d["city_code"].map(kinds)
    domain = [names[c] for c in selected]
    rng = [colours[c] for c in selected]

    hover = alt.selection_point(fields=["local_date"], nearest=True, on="pointerover", empty=False)
    base = alt.Chart(d).encode(x=alt.X("local_date:T", title=None, axis=time_axis(days)))
    lines = base.mark_line(strokeWidth=2, invalid=None).encode(
        y=alt.Y("pm25_best_mean:Q", title=t("pm25_axis")),
        color=alt.Color(
            "name:N",
            scale=alt.Scale(domain=domain, range=rng),
            legend=alt.Legend(title=None, orient="top"),
        ),
        strokeDash=alt.StrokeDash(
            "dash:N",
            scale=alt.Scale(
                domain=["sensor", "mixed", "estimated", "unavailable"],
                range=[[1, 0], [2, 3], [7, 4], [1, 4]],
            ),
            legend=None,
        ),
    )
    # direct labels at the end of each line (4 or fewer series)
    have = d.dropna(subset=["pm25_best_mean"])
    ends = have.sort_values("local_date").groupby("city_code").tail(1).copy()
    ends["spot"] = label_spots(list(ends["pm25_best_mean"]), float(have["pm25_best_mean"].max()))
    labels = (
        alt.Chart(ends)
        .mark_text(align="left", dx=8, fontSize=12, color=INK)
        .encode(x="local_date:T", y="spot:Q", text="name:N")
    )
    wide = d.pivot_table(index="local_date", columns="name", values="pm25_best_mean").reset_index()
    rule = (
        alt.Chart(wide)
        .mark_rule(color="#8593a6")
        .encode(
            x="local_date:T",
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
            tooltip=[alt.Tooltip("local_date:T", title=t("day"))]
            + [alt.Tooltip(f"{n}:Q", format=".0f") for n in domain if n in wide.columns],
        )
        .add_params(hover)
    )
    layers = (lines, rule) if is_phone() else (lines, labels, rule)  # phones: the legend only
    chart(alt.layer(*layers).properties(height=360))
    if any(k != "sensor" for k in kinds.values()):
        st.caption(t("compare_note"))

    left, right = st.columns([3, 2])
    with left:
        section(t("compare_days"))
        names_cat = cat_names()
        d["category"] = d["pm25_best_mean"].map(
            lambda v: None if level(v) is None else names_cat[level(v)]
        )
        counts = d.dropna(subset=["category"]).groupby(["name", "category"], as_index=False).size()
        counts["order"] = counts["category"].map(names_cat.index)
        bars = (
            alt.Chart(counts)
            .mark_bar(stroke="#ffffff", strokeWidth=2)
            .encode(
                y=alt.Y("name:N", title=None, sort=domain),
                x=alt.X("size:Q", title=t("days"), stack="zero"),
                color=alt.Color(
                    "category:N",
                    scale=alt.Scale(domain=names_cat, range=CAT_COLORS),
                    legend=None,
                ),
                order=alt.Order("order:Q"),
                tooltip=[
                    alt.Tooltip("name:N", title=t("city")),
                    alt.Tooltip("category:N", title=t("category")),
                    alt.Tooltip("size:Q", title=t("days")),
                ],
            )
            .properties(height=52 * len(domain) + 20)
        )
        chart(bars)
        legend(kinds=False)
    with right:
        section(t("compare_table"))
        rows = []
        for code in selected:
            g = d[d["city_code"] == code]
            pm = g["pm25_best_mean"]
            sensor = int(g["pm25_provenance"].isin(pv.SENSOR_KINDS).sum())
            rows.append(
                [
                    f"<span class='city'><i class='aq-dot' style='background:{colours[code]}'>"
                    f"</i>{html.escape(names[code])}</span>",
                    f"<span class='num'>{pm_fmt(pm.mean())}</span>",
                    f"<span class='num'>{pm_fmt(pm.max())}</span>",
                    f"<span class='num'>{int((pm >= CATEGORIES[3][2]).sum())}</span>",
                    html.escape(t("n_of_m", n=sensor, m=int(pm.count()))),
                ]
            )
        head = [t(k) for k in ("city", "mean", "worst_day", "days_unhealthy", "sensor_days")]
        write(html_table(head, rows))
        st.caption(t("cmp_units"))
