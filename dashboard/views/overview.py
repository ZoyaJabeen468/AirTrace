"""Overview (FE-1): the national picture, the map and the ranking of all 20 cities."""

from __future__ import annotations

import html
from datetime import timedelta

import altair as alt
import nav
import pandas as pd
import provenance as pv
import pydeck as pdk
import streamlit as st
from components import chart, city_row, legend, page_header, rich, section, stats, time_axis, write
from loader import alerts, table
from style import CAT_COLORS, CATEGORIES, color_rgb, level
from ui import (
    cat_name,
    cat_names,
    city_names,
    day_label,
    is_phone,
    latest_day,
    ltr,
    prov_label,
    remember,
    source_label,
    sticky_choice,
    t,
)

from views import notify

UNHEALTHY = CATEGORIES[3][2]


def todays_cities(cities: pd.DataFrame, daily: pd.DataFrame, latest) -> pd.DataFrame:
    """One row per city for the latest full day, with the words and map style it needs."""
    names = city_names(cities)
    today = daily[daily["local_date"] == latest].merge(cities, on="city_code")
    week = daily[daily["local_date"] > latest - pd.Timedelta(days=7)]
    week = week.groupby("city_code", as_index=False).agg(pm25_7d=("pm25_best_mean", "mean"))
    today = today.merge(week, on="city_code")
    today["name"] = today["city_code"].map(names)
    today["source"] = today["pm25_best_source"].map(source_label)
    today["category"] = today["pm25_best_mean"].map(cat_name)
    today["color"] = today["pm25_best_mean"].map(color_rgb)
    # P0-2: estimates are drawn as empty rings, never like a measurement
    pairs = zip(today["pm25_provenance"], today["color"], strict=True)
    styles = [pv.map_style(k, c) for k, c in pairs]
    today["fill"] = [f for f, _, _ in styles]
    today["line"] = [ln for _, ln, _ in styles]
    today["line_px"] = [w for _, _, w in styles]
    kinds = [
        pv.ranking_kind(k, c)
        for k, c in zip(today["pm25_provenance"], today["sensor_check"], strict=True)
    ]
    # full words for the map tooltip, short ones for the ranking (P0-2b: disagreeing
    # sensors are said so in both)
    today["data"] = [
        prov_label(k) + (f" · {t('prov_disagree_chip')}" if r == "disagree" else "")
        for k, r in zip(today["pm25_provenance"], kinds, strict=True)
    ]
    today["data_short"] = [t("cov_" + r) for r in kinds]
    # in screen pixels, so zooming in pulls neighbouring cities apart
    today["radius"] = 7 + today["pm25_best_mean"].clip(upper=300) * 0.045
    today["pm_txt"] = today["pm25_best_mean"].round(0).astype("Int64").astype(str)
    return today


def nation(today: pd.DataFrame, latest) -> None:
    """The answer first: how many cities have unhealthy air, and how sure that is."""
    d = today.dropna(subset=["pm25_best_mean"]).sort_values("pm25_best_mean")
    bad = int((d["pm25_best_mean"] >= UNHEALTHY).sum())
    head = t("ov_unhealthy", n=bad, m=len(today)) if bad else t("ov_none")
    cov = pv.coverage(today)
    cells = "".join(
        f"<span class='{'' if pv.is_sensor(r.pm25_provenance) else 'aq-est'}' "
        f"style='background-color:{CAT_COLORS[level(r.pm25_best_mean)]}' "
        f"title='{html.escape(r.name_)} {r.pm_txt}'></span>"
        for r in d.rename(columns={"name": "name_"}).itertuples()
    )
    n_at = d["pm25_best_mean"].map(level).value_counts()
    counts = "".join(
        f"<span><i class='aq-dot' style='background:{CAT_COLORS[i]}'></i>"
        f"<b>{n_at[i]}</b> {html.escape(name)}</span>"
        for i, name in enumerate(cat_names())
        if i in n_at
    )
    cover = rich(t("ov_cover", s=cov["sensor"], x=cov["mixed"], e=cov["estimated"]))
    write(
        f"<div class='aq-nation'><div><p class='aq-when'>"
        f"{html.escape(t('ov_when', day=day_label(latest)))}</p><h2>{html.escape(head)}</h2>"
        f"<p class='aq-cover'>{cover}</p></div>"
        f"<div><div class='aq-cells'>{cells}</div><div class='aq-counts'>{counts}</div></div></div>"
    )


def expected() -> tuple | None:
    """Tile: cities where unhealthy air is expected tomorrow (else today), from the same
    outlook as the smog alerts."""
    o = notify.outlook(alerts())
    for day, word in ((notify.today_pkt() + timedelta(days=1), "banner_tomorrow"),
                      (notify.today_pkt(), "banner_today")):  # fmt: skip
        d = o[o["day"] == day]
        if len(d):
            value = t("n_of_m", n=int((d["level"] >= 3).sum()), m=len(d))
            return t("ov_next", when=t(word)), value, t("tag_forecast")
    return None


def highlights(today: pd.DataFrame) -> pd.Series:
    """The tiles; returns the city named as the worst one."""
    ranked, measured = pv.ranking(today), pv.ranking(today, sensor_only=True)
    # the headline "worst" only from cities that were really measured, and (P0-2b) not on
    # the word of 2 sensors that disagree
    checked = measured[measured["sensor_check"] != "sensors_disagree"]

    def tile(label: str, r) -> tuple:
        return t(label), r["name"], f"{ltr(r['pm_txt'] + ' µg/m³')} · {r['category']}"

    items = []
    if len(checked):
        worst = checked.iloc[0]
        items.append(tile("worst_sensor", worst))
        if len(checked) > 1:
            items.append(tile("ov_best", checked.iloc[-1]))
    else:
        worst = ranked.iloc[0]
        label, name, text = tile("most_polluted", worst)
        items.append((label, f"{name} {pv.SYMBOL[worst['pm25_provenance']]}", text))
    middle = today["pm25_best_mean"].median()
    items.append(
        (
            t("ov_middle", m=len(today)),
            ltr(f"{middle:.0f} µg/m³"),
            t("ov_middle_note", x=f"{middle / 15:.0f}"),
        )
    )
    ahead = expected()
    if ahead:
        items.append(ahead)
    stats(items)
    return worst


def city_map(today: pd.DataFrame, phone: bool) -> None:
    cols = ["city_code", "lat", "lon", "name", "pm_txt", "category", "data", "fill", "line"]
    pick = st.session_state.setdefault("map_no", 0)  # a new map after each visit to a city
    event = st.pydeck_chart(
        pdk.Deck(
            map_style=None,
            initial_view_state=pdk.ViewState(
                latitude=30.0, longitude=69.3, zoom=4.05 if phone else 4.85
            ),
            layers=[
                pdk.Layer(
                    "ScatterplotLayer",
                    # worst cities last, so they are drawn on top
                    today.sort_values("pm25_best_mean")[[*cols, "radius", "line_px"]],
                    id="cities",
                    get_position=["lon", "lat"],
                    get_fill_color="fill",
                    get_radius="radius",
                    radius_units="'pixels'",
                    radius_scale=0.8 if phone else 1,
                    opacity=0.9,
                    stroked=True,
                    get_line_color="line",
                    get_line_width="line_px",
                    line_width_units="'pixels'",
                    pickable=True,
                    auto_highlight=True,
                )
            ],
            tooltip={
                "html": "<b>{name}</b><br/><span style='font-size:1.35em;font-weight:600'>"
                "{pm_txt}</span> µg/m³<br/>{category}<br/>{data}",
                "style": {
                    "backgroundColor": "#0e2238",
                    "color": "#ffffff",
                    "borderRadius": "4px",
                    "padding": "8px 12px",
                    "fontSize": "13px",
                },
            },
        ),
        height=400 if phone else 560,
        on_select="rerun",
        selection_mode="single-object",
        key=f"map_{pick}",
        alt=t("map_title"),
    )
    chosen = event.selection.objects.get("cities", []) if event else []
    if chosen:
        st.session_state["map_no"] = pick + 1
        nav.go("city", city=chosen[0]["city_code"])


def ranking_section(today: pd.DataFrame, phone: bool) -> None:
    section(t("ranking"), t("ov_rank_sub"))
    options = ["all", "sensor"]
    index, key = sticky_choice("rank_filter", options, "all")  # survives a language switch
    show = st.radio(
        t("rank_show"),
        options,
        index=index,
        format_func=lambda k: t("rank_all" if k == "all" else "rank_sensor"),
        horizontal=True,
        key=key,
        label_visibility="collapsed",
    )
    remember("rank_filter", show)
    rank = pv.ranking(today, sensor_only=show == "sensor")
    if rank.empty:
        st.info(t("rank_none"))
        return
    # on phones the whole list, on wide screens a scrolling list as tall as the map
    box = st.container(key="rank_list", height="content" if phone else 520, border=True, gap=None)
    with box:
        for no, r in enumerate(rank.to_dict("records"), start=1):
            # the kind of number stands right under the city's name: an estimate must
            # never pass for a measurement
            week = t("ov_week", v=ltr(f"{r['pm25_7d']:.0f}"))
            sub = f"{r['data_short']} · {week}"
            city_row("rank", r["city_code"], no, r["name"], sub, r["pm25_best_mean"])


def table_view(today: pd.DataFrame) -> None:
    with st.expander(t("ov_table")):
        cols = ["name", "data_short", "pm25_best_mean", "category", "source", "pm25_7d"]
        st.dataframe(
            pv.ranking(today)[[*cols, "pm25_mean"]],
            hide_index=True,
            column_config={
                "name": t("city"),
                "data_short": st.column_config.TextColumn(t("data_col")),
                "pm25_best_mean": st.column_config.NumberColumn(t("pm_day"), format="%.0f"),
                "category": t("category"),
                "source": t("source"),
                "pm25_7d": st.column_config.NumberColumn(t("avg_7d"), format="%.0f"),
                "pm25_mean": st.column_config.NumberColumn(t("cams_model"), format="%.0f"),
            },
        )


def month_chart(daily: pd.DataFrame, latest, phone: bool) -> alt.Chart:
    """How many cities were at each air level, day by day. Missing days stay short bars."""
    names = cat_names()
    d = daily[
        (daily["local_date"] > latest - pd.Timedelta(days=30)) & (daily["local_date"] <= latest)
    ].dropna(subset=["pm25_best_mean"])
    lv = d["pm25_best_mean"].map(level)
    counts = d.assign(lv=lv).groupby(["local_date", "lv"], as_index=False).size()
    counts["level"] = counts["lv"].map(lambda i: names[int(i)])
    return (
        alt.Chart(counts)
        .mark_bar(stroke="#ffffff", strokeWidth=1)
        .encode(
            # a real time axis: a day without any data stays an empty place
            x=alt.X("yearmonthdate(local_date):T", title=None, axis=time_axis(30)),
            y=alt.Y("size:Q", title=t("ov_cities_axis"), axis=alt.Axis(tickMinStep=5)),
            color=alt.Color(
                "level:N",
                scale=alt.Scale(domain=names, range=CAT_COLORS),
                legend=alt.Legend(title=None, orient="top", columns=2 if phone else 6),
            ),
            order=alt.Order("lv:Q", sort="descending"),
            tooltip=[
                alt.Tooltip("local_date:T", title=t("day")),
                alt.Tooltip("level:N", title=t("category")),
                alt.Tooltip("size:Q", title=t("ov_cities_axis")),
            ],
        )
        .properties(height=240)
    )


def render() -> None:
    cities = table("cities")
    daily = table("city_daily")
    latest = latest_day(daily)
    phone = is_phone()
    today = todays_cities(cities, daily, latest)

    page_header(t("ov_title"), t("ov_intro"))
    nation(today, latest)
    worst = highlights(today)

    left, right = st.columns([6, 5], gap="medium")
    with left:
        section(t("map_title"), t("ov_map_sub", day=day_label(latest)))
        city_map(today, phone)
        legend()
        ranked = pv.ranking(today)
        top = ranked.iloc[0]
        if not pv.is_sensor(top["pm25_provenance"]) and top["name"] != worst["name"]:
            st.caption(t("worst_estimate_note", city=top["name"], pm=top["pm_txt"]))
    with right:
        ranking_section(today, phone)
    table_view(today)

    section(t("ov_month"), t("ov_month_sub"))
    chart(month_chart(daily, latest, phone))
    with st.expander(t("how_title")):
        st.markdown(t("how_text"))
