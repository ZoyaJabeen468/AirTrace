"""Compare up to 4 cities: daily PM2.5, days per EPA category and a summary table."""

from __future__ import annotations

import altair as alt
import pandas as pd
import provenance as pv
import streamlit as st
from loader import table
from style import CAT_COLORS, CATEGORIES, SERIES, chart_theme, level
from ui import cat_names, city_names, latest_day, t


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


def render() -> None:
    cities = table("cities")
    daily = table("city_daily")
    names = city_names(cities)
    latest = latest_day(daily)

    c1, c2 = st.columns([3, 1])
    selected = c1.multiselect(
        t("compare_pick"),
        list(cities["city_code"]),
        default=["LHE", "KHI", "ISB", "PEW"],
        max_selections=4,
        format_func=names.get,
        key="compare_cities",
    )
    days = c2.select_slider(
        t("period"),
        options=[30, 90, 180, 365, 730],
        value=90,
        format_func=lambda d: t("days_n", n=d),
        key="compare_days",
    )
    if not selected:
        st.info(t("compare_need"))
        return
    colours = stable_colours(selected)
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

    st.subheader(t("compare_trend"))
    hover = alt.selection_point(fields=["local_date"], nearest=True, on="pointerover", empty=False)
    base = alt.Chart(d).encode(x=alt.X("local_date:T", title=None))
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
    ends = have.sort_values("local_date").groupby("city_code").tail(1)
    labels = (
        alt.Chart(ends)
        .mark_text(align="left", dx=6, fontSize=12, color="#191919")
        .encode(x="local_date:T", y="pm25_best_mean:Q", text="name:N")
    )
    wide = d.pivot_table(index="local_date", columns="name", values="pm25_best_mean").reset_index()
    rule = (
        alt.Chart(wide)
        .mark_rule(color="#9e9e9e")
        .encode(
            x="local_date:T",
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
            tooltip=[alt.Tooltip("local_date:T", title=t("day"))]
            + [alt.Tooltip(f"{n}:Q", format=".0f") for n in domain if n in wide.columns],
        )
        .add_params(hover)
    )
    st.altair_chart(
        chart_theme(alt.layer(lines, labels, rule).properties(height=340)),
        use_container_width=True,
    )
    if any(k != "sensor" for k in kinds.values()):
        st.caption(t("compare_note"))

    left, right = st.columns([3, 2])
    with left:
        st.subheader(t("compare_days"))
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
                    legend=alt.Legend(title=t("category"), orient="bottom", columns=3),
                ),
                order=alt.Order("order:Q"),
                tooltip=[
                    alt.Tooltip("name:N", title=t("city")),
                    alt.Tooltip("category:N", title=t("category")),
                    alt.Tooltip("size:Q", title=t("days")),
                ],
            )
            .properties(height=60 * len(domain) + 20)
        )
        st.altair_chart(chart_theme(bars), use_container_width=True)
    with right:
        st.subheader(t("compare_table"))
        summary = d.groupby("name").agg(
            mean=("pm25_best_mean", "mean"),
            worst=("pm25_best_mean", "max"),
            unhealthy=(
                "pm25_best_mean",
                lambda s: int((s >= CATEGORIES[3][2]).sum()),
            ),
            sensor_days=("pm25_provenance", lambda s: int(s.isin(pv.SENSOR_KINDS).sum())),
            days_with=("pm25_best_mean", "count"),
        )
        summary["sensor_days"] = [
            f"{a} / {b}" for a, b in zip(summary["sensor_days"], summary["days_with"], strict=True)
        ]
        summary = summary.drop(columns="days_with")
        summary = summary.reindex(domain).reset_index()
        st.dataframe(
            summary,
            hide_index=True,
            column_config={
                "name": t("city"),
                "mean": st.column_config.NumberColumn(t("mean"), format="%.0f"),
                "worst": st.column_config.NumberColumn(t("worst_day"), format="%.0f"),
                "unhealthy": st.column_config.NumberColumn(t("days_unhealthy")),
                "sensor_days": t("sensor_days"),
            },
        )
