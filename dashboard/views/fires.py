"""Fires & smoke (FE-2, Fix 3): hotspots, today's upwind smoke risk, its history and limits."""

from __future__ import annotations

import altair as alt
import pandas as pd
import pydeck as pdk
import streamlit as st
from loader import has, smoke_daily, table
from style import chart_theme
from ui import band, city_names, is_phone, latest_day, ltr, t


def render() -> None:
    cities = table("cities")
    names = city_names(cities)
    latest = latest_day(table("city_daily"))
    fires = table("fires_recent")
    attr = smoke_daily()

    st.subheader(t("fires_title"))
    f1, f2, f3 = st.columns(3)
    f1.metric(t("detections"), f"{len(fires):,}")
    f2.metric(t("high_conf"), f"{(fires['confidence'] == 'high').sum():,}")
    f3.metric(t("fire_power"), ltr(f"{fires['frp_mw'].sum() / 1000:,.0f} GW"))
    pts = cities.assign(name=cities["city_code"].map(names))
    st.pydeck_chart(
        pdk.Deck(
            map_style=None,
            initial_view_state=pdk.ViewState(
                latitude=30.5, longitude=71.0, zoom=3.9 if is_phone() else 4.6
            ),
            layers=[
                pdk.Layer(
                    "ScatterplotLayer",
                    fires,
                    get_position=["lon", "lat"],
                    get_fill_color=[244, 114, 48, 160],
                    get_radius=2500,
                    radius_min_pixels=1.5,
                    pickable=True,
                ),
                pdk.Layer(
                    "ScatterplotLayer",
                    pts,
                    get_position=["lon", "lat"],
                    get_fill_color=[25, 25, 25, 230],
                    get_radius=7000,
                    radius_min_pixels=4,
                    pickable=True,
                ),
            ],
            tooltip={"html": "{name}{acq_ts_utc}<br/>{frp_mw} MW {confidence}"},
        ),
        height=360 if is_phone() else 440,
    )
    st.caption(t("fires_caption"))

    st.subheader(t("attr_title"))
    st.caption(t("attr_caption"))
    today = attr[attr["local_date"] == latest].copy()
    today["name"] = today["city_code"].map(names)
    today["smoke_risk_band"] = today["smoke_risk_band"].map(band)
    today = today.sort_values("smoke_risk_score", ascending=False)
    st.dataframe(
        today[
            [
                "name",
                "smoke_risk_score",
                "smoke_risk_band",
                "upwind_fires_48h",
                "fires_last_48h",
                "wind_from_deg_48h",
                "pm25_best_mean",
            ]
        ],
        hide_index=True,
        column_config={
            "name": t("city"),
            "smoke_risk_score": st.column_config.ProgressColumn(
                t("score_0_100"), min_value=0, max_value=100, format="%.0f"
            ),
            "smoke_risk_band": t("band"),
            "upwind_fires_48h": t("upwind_fires"),
            "fires_last_48h": t("all_fires"),
            "wind_from_deg_48h": st.column_config.NumberColumn(
                t("wind_from") + " (°)", format="%.0f"
            ),
            "pm25_best_mean": st.column_config.NumberColumn(t("pm25"), format="%.0f"),
        },
    )
    codes = list(cities["city_code"])
    default = st.session_state.get("city", "LHE")
    code = st.selectbox(
        t("city_history"),
        codes,
        index=codes.index(default) if default in codes else 0,
        format_func=names.get,
        key="fire_city",
    )
    h = attr[(attr["city_code"] == code) & (attr["local_date"] > latest - pd.Timedelta(days=120))]
    bars = (
        alt.Chart(h)
        .mark_bar(color="#f47230", cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
        .encode(
            x=alt.X("local_date:T", title=None),
            y=alt.Y("smoke_risk_score:Q", title=t("attr_score"), scale=alt.Scale(domain=[0, 100])),
            tooltip=[
                alt.Tooltip("local_date:T", title=t("day")),
                alt.Tooltip("smoke_risk_score:Q", format=".0f", title=t("attr_score")),
                alt.Tooltip("upwind_fires_48h:Q", title=t("upwind_fires")),
                alt.Tooltip("pm25_best_mean:Q", format=".0f", title=t("pm25")),
            ],
        )
        .properties(height=220)
    )
    st.altair_chart(chart_theme(bars), use_container_width=True)

    if has("smoke_vs_pm25"):
        rel = table("smoke_vs_pm25")
        season = "Oct-Nov (rice stubble)"
        allc = rel[(rel["city_code"] == "ALL") & (rel["season"] == season)]
        cities = rel[(rel["city_code"] != "ALL") & (rel["season"] == season)]
        if len(allc) and len(cities):
            r = allc.iloc[0]
            beyond = cities["corr_load_beyond_today"].dropna()
            with st.expander(t("limits_title"), expanded=True):
                st.markdown(
                    t(
                        "limits_text",
                        low=f"{r['next_pm25_no_smoke']:.0f}",
                        high=f"{r['next_pm25_high_very_high']:.0f}",
                        beyond=f"{beyond.median():.2f}",
                        pos=int((beyond > 0).sum()),
                        n=len(beyond),
                    )
                )
