"""Fires & smoke (FE-2, Fix 3): hotspots, today's upwind smoke risk, its history and limits."""

from __future__ import annotations

import html

import altair as alt
import pandas as pd
import pydeck as pdk
import streamlit as st
from components import chart, page_header, section, stats, time_axis, write
from loader import has, smoke_daily, table
from style import FIRE, INK
from ui import band, city_names, compass, is_phone, latest_day, ltr, pkt, t


def render() -> None:
    cities = table("cities")
    names = city_names(cities)
    latest = latest_day(table("city_daily"))
    fires = table("fires_recent")
    attr = smoke_daily()

    page_header(t("page_fires"), t("fr_intro"))
    stats(
        [
            (t("detections"), f"{len(fires):,}", t("fr_period")),
            (t("high_conf"), f"{(fires['confidence'] == 'high').sum():,}", t("fr_high_note")),
            (t("fire_power"), ltr(f"{fires['frp_mw'].sum() / 1000:,.0f} GW"), None),
        ]
    )
    section(t("fires_title"), t("fires_caption"))
    phone = is_phone()
    dots = fires[["lat", "lon"]].copy()
    dots["tip"] = [
        f"<b>{html.escape(t('fr_fire'))}</b><br/>{pkt(ts)}<br/>{mw:.0f} MW · "
        f"{html.escape(t('fr_conf_' + c) if c in ('low', 'nominal', 'high') else str(c))}"
        for ts, mw, c in zip(fires["acq_ts_utc"], fires["frp_mw"], fires["confidence"], strict=True)
    ]
    pts = cities[["lat", "lon"]].assign(
        name=cities["city_code"].map(names), tip="<b>" + cities["city_code"].map(names) + "</b>"
    )
    st.pydeck_chart(
        pdk.Deck(
            map_style=None,
            initial_view_state=pdk.ViewState(
                latitude=29.6, longitude=70.5, zoom=3.9 if phone else 4.75
            ),
            layers=[
                pdk.Layer(
                    "ScatterplotLayer",
                    dots,
                    get_position=["lon", "lat"],
                    get_fill_color=[*(int(FIRE[i : i + 2], 16) for i in (1, 3, 5)), 150],
                    get_radius=2500,
                    radius_min_pixels=1.5,
                    pickable=True,
                ),
                pdk.Layer(
                    "ScatterplotLayer",
                    pts,
                    get_position=["lon", "lat"],
                    get_fill_color=[*(int(INK[i : i + 2], 16) for i in (1, 3, 5)), 255],
                    get_line_color=[255, 255, 255],
                    stroked=True,
                    get_radius=5,
                    radius_units="'pixels'",
                    get_line_width=1.5,
                    line_width_units="'pixels'",
                    pickable=True,
                ),
            ],
            tooltip={
                "html": "{tip}",
                "style": {
                    "backgroundColor": "#0e2238",
                    "color": "#ffffff",
                    "borderRadius": "4px",
                    "padding": "8px 12px",
                    "fontSize": "13px",
                },
            },
        ),
        height=380 if phone else 520,
        alt=t("fires_title"),
    )
    write(
        f"<div class='aq-legend'><span><i class='aq-dot' style='background:{FIRE}'></i>"
        f"{html.escape(t('fr_fire'))}</span><span><i class='aq-dot' style='background:{INK}'></i>"
        f"{html.escape(t('city'))}</span></div>"
    )

    section(t("attr_title"), t("attr_caption"))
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
        ].assign(wind_from_deg_48h=lambda x: x["wind_from_deg_48h"].map(compass)),
        hide_index=True,
        height="content",
        column_config={
            "name": t("city"),
            "smoke_risk_score": st.column_config.ProgressColumn(
                t("score_0_100"), min_value=0, max_value=100, format="%.0f"
            ),
            "smoke_risk_band": t("band"),
            "upwind_fires_48h": t("upwind_fires"),
            "fires_last_48h": t("all_fires"),
            "wind_from_deg_48h": t("wind_from"),
            "pm25_best_mean": st.column_config.NumberColumn(t("pm25"), format="%.0f"),
        },
    )
    section(t("fr_history"), t("fr_history_sub"))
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
        .mark_bar(color=FIRE, cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
        .encode(
            x=alt.X("local_date:T", title=None, axis=time_axis(120)),
            y=alt.Y("smoke_risk_score:Q", title=t("attr_score"), scale=alt.Scale(domain=[0, 100])),
            tooltip=[
                alt.Tooltip("local_date:T", title=t("day")),
                alt.Tooltip("smoke_risk_score:Q", format=".0f", title=t("attr_score")),
                alt.Tooltip("upwind_fires_48h:Q", title=t("upwind_fires")),
                alt.Tooltip("pm25_best_mean:Q", format=".0f", title=t("pm25")),
            ],
        )
        .properties(height=240)
    )
    chart(bars)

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
