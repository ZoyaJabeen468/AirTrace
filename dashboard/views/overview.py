"""Overview (FE-1): today's map and ranking of all 20 cities."""

from __future__ import annotations

import nav
import pandas as pd
import provenance as pv
import pydeck as pdk
import streamlit as st
from loader import table
from style import CATEGORIES, color_rgb
from ui import (
    cat_name,
    city_names,
    day_label,
    is_phone,
    latest_day,
    prov_label,
    remember,
    source_label,
    sticky_choice,
    t,
)


def render() -> None:
    cities = table("cities")
    daily = table("city_daily")
    latest = latest_day(daily)
    phone = is_phone()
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
    today["line_w"] = [w for _, _, w in styles]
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
    today["radius"] = 12000 + today["pm25_best_mean"].clip(upper=300) * 250
    # outline in metres like the radius (a ring about 1/8 of it; estimates thicker)
    today["line_m"] = today["radius"] * today["line_w"] / 16
    today["pm_txt"] = today["pm25_best_mean"].round(0).astype("Int64").astype(str)

    st.markdown(t("pm_intro"))
    cov = pv.coverage(today)
    st.markdown(
        t(
            "coverage_line",
            day=day_label(latest),
            s=cov["sensor"],
            m=cov["total"],
            x=cov["mixed"],
            e=cov["estimated"],
        )
    )
    ranked = pv.ranking(today)
    measured = pv.ranking(today, sensor_only=True)
    unhealthy = int((today["pm25_best_mean"] >= CATEGORIES[3][2]).sum())
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(t("day_shown"), day_label(latest))
    # the headline "worst" only from cities that were really measured, and (P0-2b) not on
    # the word of 2 sensors that disagree
    checked = measured[measured["sensor_check"] != "sensors_disagree"]
    if len(checked):
        worst = checked.iloc[0]
        k2.metric(f"{t('worst_sensor')} · {worst['pm25_best_mean']:.0f} µg/m³", worst["name"])
    else:
        worst = ranked.iloc[0]
        k2.metric(
            f"{t('most_polluted')} · {worst['pm25_best_mean']:.0f} µg/m³",
            f"{worst['name']} {pv.SYMBOL[worst['pm25_provenance']]}",
        )
    k3.metric(t("unhealthy_cities"), t("n_of_m", n=unhealthy, m=len(today)))
    k4.metric(
        t("who_vs"),
        t("who_times", x=f"{(today['pm25_best_mean'] / 15).median():.0f}"),
        help=t("who_help"),
    )

    left, right = st.columns([3, 2])
    with left:
        st.subheader(t("map_title"))
        st.pydeck_chart(
            pdk.Deck(
                map_style=None,
                initial_view_state=pdk.ViewState(
                    latitude=30.0, longitude=69.5, zoom=4.0 if phone else 4.3
                ),
                layers=[
                    pdk.Layer(
                        "ScatterplotLayer",
                        today,
                        get_position=["lon", "lat"],
                        get_fill_color="fill",
                        get_radius="radius",
                        opacity=0.9,
                        stroked=True,
                        get_line_color="line",
                        get_line_width="line_m",
                        line_width_min_pixels=1.5,
                        radius_min_pixels=6,
                        pickable=True,
                    )
                ],
                tooltip={
                    "html": "<b>{name}</b><br/>PM2.5 {pm_txt} µg/m³<br/>{category}<br/>{data}"
                },
            ),
            height=380 if phone else 470,
        )
        st.caption(t("map_caption"))
        if 0 < len(measured) < len(ranked):
            top = ranked.iloc[0]
            if not pv.is_sensor(top["pm25_provenance"]) and top["name"] != worst["name"]:
                st.caption(
                    t("worst_estimate_note", city=top["name"], pm=f"{top['pm25_best_mean']:.0f}")
                )
    with right:
        st.subheader(t("ranking"))
        options = ["all", "sensor"]
        index, key = sticky_choice("rank_filter", options, "all")  # survives a language switch
        show = st.radio(
            t("rank_show"),
            options,
            index=index,
            format_func=lambda k: t("rank_all" if k == "all" else "rank_sensor"),
            horizontal=True,
            key=key,
        )
        remember("rank_filter", show)
        rank = pv.ranking(today, sensor_only=show == "sensor")
        if rank.empty:
            st.info(t("rank_none"))
            return
        province = "province"
        # the data column sits next to the city, on phones too and in Urdu (whose wider
        # script pushed it off-screen): an estimate must never pass for a measurement
        cols = ["name", "data_short", "pm25_best_mean", "category"]
        if not phone:
            cols = [
                "name", "data_short", "pm25_best_mean", "category", "source", "pm25_7d", "pm25_mean"
            ]  # fmt: skip
        view = rank[cols]
        event = st.dataframe(
            view,
            hide_index=True,
            height=430,
            on_select="rerun",
            selection_mode="single-row",
            key="rank_table",
            column_config={
                "name": t("city"),
                province: t("province"),
                "pm25_best_mean": st.column_config.NumberColumn(t("pm_day"), format="%.0f"),
                "source": t("source"),
                "pm25_mean": st.column_config.NumberColumn(t("cams_model"), format="%.0f"),
                "category": t("category"),
                "data_short": st.column_config.TextColumn(t("data_col"), width="small"),
                "pm25_7d": st.column_config.NumberColumn(t("avg_7d"), format="%.0f"),
            },
        )
        st.caption(t("open_city"))
    with st.expander(t("how_title")):
        st.markdown(t("how_text"))
        rows = event.selection.rows if event else []
        if rows:
            code = rank.loc[rows[0], "city_code"]
            st.session_state.pop("rank_table", None)
            nav.go("city", city=code)
