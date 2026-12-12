"""AirTrace dashboard (Module 9): air quality, fires, forecasts and data reliability for
20 Pakistani cities. Reads only the open dataset, so what you see is what you can download.

    streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import altair as alt
import pandas as pd
import pydeck as pdk
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
from loader import download_link, metadata, readme, table  # noqa: E402
from style import (  # noqa: E402
    CAT_COLORS,
    CAT_NAMES,
    MODEL_COLORS,
    MODEL_NAMES,
    category,
    category_bands,
    color_of,
)

st.set_page_config(page_title="AirTrace · Pakistan air quality", page_icon="🌫️", layout="wide")

cities = table("cities")
daily = table("city_daily")
meta = metadata()
CITY_LABEL = {r.city_code: f"{r.city_name} · {r.city_name_ur}" for r in cities.itertuples()}

st.title("AirTrace · Pakistan air quality")
st.caption(
    f"Data refreshed {meta['refreshed_at_utc'].replace('T', ' ')[:16]} UTC · "
    "PM2.5 in µg/m³ · days in Pakistan time · a student project, not an official advisory"
)

# the latest day that is complete (20+ hours) for most cities
full = daily[daily["hours_with_pm25"] >= 20]
per_day = full.groupby("local_date")["city_code"].nunique()
latest = per_day[per_day >= per_day.max() * 0.8].index.max()

tab_now, tab_fire, tab_fc, tab_dq, tab_open = st.tabs(
    ["Overview", "Fires & smoke", "Forecasts", "Data reliability", "Open data"]
)

# ------------------------------------------------------------------ Overview (FE-1)
with tab_now:
    today = daily[daily["local_date"] == latest].merge(cities, on="city_code")
    week = daily[daily["local_date"] > latest - pd.Timedelta(days=7)]
    week = week.groupby("city_code", as_index=False).agg(
        pm25_7d=("pm25_mean", "mean"), sensor_7d=("sensor_pm25_mean", "mean")
    )
    today = today.merge(week, on="city_code")
    today["category"] = today["pm25_mean"].map(category)
    today["color"] = today["pm25_mean"].map(color_of)
    today["radius"] = 12000 + today["pm25_mean"].clip(upper=300) * 250

    worst = today.sort_values("pm25_mean", ascending=False).iloc[0]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Day shown", latest.strftime("%d %b %Y"))
    k2.metric("Most polluted", f"{worst['city_name']} · {worst['pm25_mean']:.0f}")
    k3.metric("Cities Unhealthy or worse", f"{(today['pm25_mean'] >= 55.5).sum()} of {len(today)}")
    k4.metric(
        "Median city vs WHO daily guideline",
        f"{(today['pm25_mean'] / 15).median():.0f}× the limit",
        help="WHO 2021 guideline: 15 µg/m³ as a 24-hour mean",
    )

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Map: daily average PM2.5")
        st.pydeck_chart(
            pdk.Deck(
                map_style=None,
                initial_view_state=pdk.ViewState(latitude=30.0, longitude=69.5, zoom=4.3),
                layers=[
                    pdk.Layer(
                        "ScatterplotLayer",
                        today,
                        get_position=["lon", "lat"],
                        get_fill_color="color",
                        get_radius="radius",
                        opacity=0.8,
                        stroked=True,
                        get_line_color=[255, 255, 255],
                        line_width_min_pixels=1,
                        radius_min_pixels=6,
                        pickable=True,
                    )
                ],
                tooltip={
                    "html": "<b>{city_name}</b> · {city_name_ur}<br/>"
                    "PM2.5 {pm25_mean} µg/m³<br/>{category}",
                },
            ),
            height=460,
        )
        st.caption("Circle colour = EPA category, size = PM2.5. Hover a city for details.")
    with right:
        st.subheader("City ranking")
        rank = today.sort_values("pm25_mean", ascending=False)[
            [
                "city_name",
                "city_name_ur",
                "province",
                "pm25_mean",
                "category",
                "pm25_7d",
                "sensor_7d",
            ]
        ]
        st.dataframe(
            rank,
            hide_index=True,
            height=460,
            column_config={
                "city_name": "City",
                "city_name_ur": "شہر",
                "province": "Province",
                "pm25_mean": st.column_config.NumberColumn("PM2.5 day", format="%.0f"),
                "category": "EPA category",
                "pm25_7d": st.column_config.NumberColumn("7-day avg", format="%.0f"),
                "sensor_7d": st.column_config.NumberColumn(
                    "Sensors 7-day",
                    format="%.0f",
                    help="Average of ground sensors in the city (blank = none)",
                ),
            },
        )

    st.subheader("Trend")
    c1, c2 = st.columns([2, 1])
    city = c1.selectbox(
        "City",
        cities["city_code"],
        format_func=CITY_LABEL.get,
        index=int((cities["city_code"] == "LHE").idxmax()),
    )
    days = c2.select_slider(
        "Period", options=[30, 90, 180, 365, 730], value=180, format_func=lambda d: f"{d} days"
    )
    d = daily[
        (daily["city_code"] == city) & (daily["local_date"] > latest - pd.Timedelta(days=days))
    ]
    long = d.melt(
        id_vars="local_date",
        value_vars=["pm25_mean", "sensor_pm25_mean"],
        var_name="series",
        value_name="pm25",
    ).dropna()
    long["series"] = long["series"].map(
        {"pm25_mean": "CAMS model", "sensor_pm25_mean": "Ground sensors"}
    )
    y_max = max(60.0, float(long["pm25"].max() or 0) * 1.05)
    hover = alt.selection_point(fields=["local_date"], nearest=True, on="pointerover", empty=False)
    lines = (
        alt.Chart(long)
        .mark_line(strokeWidth=2)
        .encode(
            x=alt.X("local_date:T", title=None),
            y=alt.Y("pm25:Q", title="PM2.5 (µg/m³)", scale=alt.Scale(domain=[0, y_max])),
            color=alt.Color(
                "series:N",
                scale=alt.Scale(
                    domain=["CAMS model", "Ground sensors"], range=["#00b894", "#191919"]
                ),
                legend=alt.Legend(title=None, orient="top"),
            ),
            strokeDash=alt.StrokeDash(
                "series:N",
                scale=alt.Scale(domain=["CAMS model", "Ground sensors"], range=[[1, 0], [1, 0]]),
                legend=None,
            ),
        )
    )
    rule = (
        alt.Chart(long)
        .mark_rule(color="#9e9e9e")
        .encode(
            x="local_date:T",
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
            tooltip=[
                alt.Tooltip("local_date:T", title="Day"),
                alt.Tooltip("series:N"),
                alt.Tooltip("pm25:Q", format=".0f"),
            ],
        )
        .add_params(hover)
    )
    st.altair_chart(
        alt.layer(category_bands(y_max), lines, rule).resolve_scale(color="independent"),
        use_container_width=True,
    )
    st.caption(
        "The CAMS model is complete but reads low; ground sensors are the reality where "
        "they exist (see Data reliability)."
    )

# ------------------------------------------------------------ Fires & smoke (FE-2)
with tab_fire:
    fires = table("fires_recent")
    attr = table("fire_attribution_daily")
    st.subheader("Fire hotspots, last 14 days")
    f1, f2, f3 = st.columns(3)
    f1.metric("Detections", f"{len(fires):,}")
    f2.metric("High confidence", f"{(fires['confidence'] == 'high').sum():,}")
    f3.metric("Total fire power", f"{fires['frp_mw'].sum() / 1000:,.0f} GW")
    st.pydeck_chart(
        pdk.Deck(
            map_style=None,
            initial_view_state=pdk.ViewState(latitude=30.5, longitude=71.5, zoom=4.6),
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
                    cities,
                    get_position=["lon", "lat"],
                    get_fill_color=[25, 25, 25, 230],
                    get_radius=7000,
                    radius_min_pixels=4,
                    pickable=True,
                ),
            ],
            tooltip={"html": "{city_name}{acq_ts_utc}<br/>{frp_mw} MW {confidence}"},
        ),
        height=440,
    )
    st.caption("Orange = a satellite fire detection (NASA FIRMS); black = a monitored city.")

    st.subheader("Smoke attribution: fires upwind in the last 48 hours")
    today_attr = attr[attr["local_date"] == latest].merge(cities, on="city_code")
    today_attr = today_attr.sort_values("attribution_score", ascending=False)
    st.dataframe(
        today_attr[
            [
                "city_name",
                "attribution_score",
                "attribution_band",
                "upwind_fires_48h",
                "fires_last_48h",
                "wind_from_deg_48h",
                "pm25_mean",
            ]
        ],
        hide_index=True,
        column_config={
            "city_name": "City",
            "attribution_score": st.column_config.ProgressColumn(
                "Score (0-100)", min_value=0, max_value=100, format="%.0f"
            ),
            "attribution_band": "Band",
            "upwind_fires_48h": "Upwind fires",
            "fires_last_48h": "All fires ≤300 km",
            "wind_from_deg_48h": st.column_config.NumberColumn("Wind from (°)", format="%.0f"),
            "pm25_mean": st.column_config.NumberColumn("PM2.5", format="%.0f"),
        },
    )
    city_f = st.selectbox(
        "City history",
        cities["city_code"],
        format_func=CITY_LABEL.get,
        index=int((cities["city_code"] == "LHE").idxmax()),
        key="fcity",
    )
    h = attr[(attr["city_code"] == city_f) & (attr["local_date"] > latest - pd.Timedelta(days=120))]
    st.altair_chart(
        alt.Chart(h)
        .mark_bar(color="#f47230", cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
        .encode(
            x=alt.X("local_date:T", title=None),
            y=alt.Y(
                "attribution_score:Q", title="Attribution score", scale=alt.Scale(domain=[0, 100])
            ),
            tooltip=[
                alt.Tooltip("local_date:T", title="Day"),
                alt.Tooltip("attribution_score:Q", format=".0f", title="Score"),
                alt.Tooltip("upwind_fires_48h:Q", title="Upwind fires"),
                alt.Tooltip("pm25_mean:Q", format=".0f", title="PM2.5"),
            ],
        )
        .properties(height=220),
        use_container_width=True,
    )
    rel = table("attribution_vs_pm25")
    allc = rel[rel["city_code"] == "ALL"].set_index("season")
    if "Oct-Nov (rice stubble)" in allc.index:
        r = allc.loc["Oct-Nov (rice stubble)"]
        st.info(
            f"In rice-stubble season (Oct–Nov), next-day PM2.5 averaged "
            f"**{r['next_pm25_no_smoke']:.0f} µg/m³ after days with no upwind smoke** and "
            f"**{r['next_pm25_high_severe']:.0f} after High/Severe smoke days** (all cities). "
            f"Within a single city the day-to-day link is weak: weather drives most changes."
        )

# ------------------------------------------------------------------ Forecasts (FE-2, FE-3)
with tab_fc:
    fc = table("forecasts_latest").merge(cities, on="city_code")
    st.subheader("Latest forecasts: daily mean PM2.5")
    wide = fc.pivot_table(
        index=["city_name", "target_date"], columns="model", values="predicted_pm25"
    ).reset_index()
    for m in ("lightgbm", "lstm", "cams"):
        if m in wide:
            wide[f"{m}_cat"] = wide[m].map(category)
    ours = fc[fc["model"] != "cams"]
    if not ours.empty:  # the days our models forecast; CAMS shown for the same days
        wide = wide[wide["target_date"].isin(ours["target_date"].unique())]
    wide = wide.sort_values(["target_date", "city_name"])
    st.dataframe(
        wide,
        hide_index=True,
        column_config={
            "city_name": "City",
            "target_date": st.column_config.DateColumn("For day"),
            "lightgbm": st.column_config.NumberColumn("LightGBM", format="%.0f"),
            "lightgbm_cat": "LightGBM category",
            "lstm": st.column_config.NumberColumn("LSTM", format="%.0f"),
            "lstm_cat": "LSTM category",
            "cams": st.column_config.NumberColumn("CAMS", format="%.0f"),
            "cams_cat": "CAMS category",
        },
    )
    st.caption(
        "Our models forecast cities with ground sensors (their training truth); "
        "CAMS covers all 20. CAMS reads ~30 µg/m³ below the sensors."
    )

    st.subheader("Scorecard: how accurate is each forecast?")
    sc = table("forecast_scorecard")
    fset = st.radio(
        "Forecasts",
        ["backtest", "live"],
        horizontal=True,
        format_func={
            "backtest": "Backtest (Nov 2025 → now)",
            "live": "Live (stored since Dec 2026)",
        }.get,
    )
    allyear = sc[
        (sc["forecast_set"] == fset) & (sc["city_code"] == "ALL") & (sc["season"] == "All year")
    ].copy()
    if allyear.empty:
        st.warning("No scored forecasts in this set yet: the truth for them isn't in.")
    else:
        allyear["Model"] = allyear["model"].map(MODEL_NAMES)
        allyear["Horizon"] = allyear["lead_day"].map({1: "Tomorrow", 2: "Day after"})
        domain = [MODEL_NAMES[m] for m in ("persistence", "lightgbm", "lstm", "cams")]
        colors = ["#9e9e9e", MODEL_COLORS["lightgbm"], MODEL_COLORS["lstm"], MODEL_COLORS["cams"]]
        st.altair_chart(
            alt.Chart(allyear)
            .mark_bar(cornerRadiusEnd=4, height={"band": 0.8})
            .encode(
                y=alt.Y("Model:N", sort=domain, title=None),
                x=alt.X("mae:Q", title="Mean absolute error (µg/m³), lower is better"),
                color=alt.Color(
                    "Model:N", scale=alt.Scale(domain=domain, range=colors), legend=None
                ),
                row=alt.Row("Horizon:N", title=None, sort=["Tomorrow", "Day after"]),
                tooltip=[
                    "Model",
                    "Horizon",
                    alt.Tooltip("forecasts:Q", title="Forecasts"),
                    alt.Tooltip("mae:Q", title="MAE"),
                    alt.Tooltip("rmse:Q", title="RMSE"),
                    alt.Tooltip("skill_vs_persistence_pct:Q", title="Skill vs persistence %"),
                ],
            )
            .properties(height=130),
            use_container_width=True,
        )
        st.caption(
            "Skill = how much smaller the error is than 'tomorrow = today' on the same days."
        )
        by = sc[(sc["forecast_set"] == fset) & (sc["model"] != "persistence")]
        tab_season, tab_city = st.tabs(["By season", "By city"])
        with tab_season:
            t = (
                by[by["city_code"] == "ALL"]
                .pivot_table(
                    index=["season", "lead_day"], columns="model", values="skill_vs_persistence_pct"
                )
                .reset_index()
            )
            st.dataframe(
                t,
                hide_index=True,
                column_config={
                    "lead_day": "Days ahead",
                    **{
                        m: st.column_config.NumberColumn(f"{MODEL_NAMES[m]} skill %", format="%.1f")
                        for m in MODEL_NAMES
                        if m != "persistence"
                    },
                },
            )
        with tab_city:
            t = (
                by[(by["season"] == "All year") & (by["city_code"] != "ALL")]
                .merge(cities, on="city_code")
                .pivot_table(index=["city_name", "lead_day"], columns="model", values="mae")
                .reset_index()
            )
            st.dataframe(
                t,
                hide_index=True,
                column_config={
                    "city_name": "City",
                    "lead_day": "Days ahead",
                    **{
                        m: st.column_config.NumberColumn(f"{MODEL_NAMES[m]} MAE", format="%.1f")
                        for m in MODEL_NAMES
                        if m != "persistence"
                    },
                },
            )

# ------------------------------------------------------------ Data reliability (FE-3)
with tab_dq:
    relia = table("source_reliability")
    scored = relia[relia["reliability_score"].notna()]
    last_month = scored["month"].max()
    st.subheader(f"Source reliability, {last_month:%B %Y}")
    st.caption(
        "Score 0-100 = 20 % completeness + 20 % validity (not stuck / outlier) + "
        "60 % agreement with the best ground truth in the city."
    )
    lm = scored[scored["month"] == last_month]
    k = st.columns(3)
    for col, (stype, label) in zip(
        k,
        [
            ("reference", "Reference monitors"),
            ("low_cost", "Low-cost sensors"),
            ("model", "CAMS model"),
        ],
        strict=True,
    ):
        part = lm[lm["source_type"] == stype]
        if part.empty:  # e.g. the reference monitors stopped reporting: show their last month
            older = scored[scored["source_type"] == stype]
            if not older.empty:
                part = older[older["month"] == older["month"].max()]
                label = f"{label} ({part['month'].iloc[0]:%b %Y}, last data)"
        col.metric(
            label,
            "–" if part.empty else f"{part['reliability_score'].mean():.0f} / 100",
            help=f"{len(part)} sources scored this month",
        )
    city_rel = (
        lm.groupby(["city_code", "source_type"], as_index=False)["reliability_score"]
        .mean()
        .pivot(index="city_code", columns="source_type", values="reliability_score")
        .reset_index()
        .merge(cities[["city_code", "city_name"]], on="city_code")
    )
    city_rel = city_rel[
        ["city_name"] + [c for c in ("low_cost", "model", "reference") if c in city_rel]
    ]
    st.dataframe(
        city_rel,
        hide_index=True,
        column_config={
            "city_name": "City",
            "low_cost": st.column_config.ProgressColumn(
                "Low-cost sensors", min_value=0, max_value=100, format="%.0f"
            ),
            "model": st.column_config.ProgressColumn(
                "CAMS model", min_value=0, max_value=100, format="%.0f"
            ),
            "reference": st.column_config.ProgressColumn(
                "Reference", min_value=0, max_value=100, format="%.0f"
            ),
        },
    )
    st.subheader("How far off is the CAMS model? (mean bias vs ground truth)")
    bias = (
        scored[scored["source_type"] == "model"]
        .groupby("city_code", as_index=False)["mean_bias_pm25"]
        .mean()
        .merge(cities, on="city_code")
    )
    st.altair_chart(
        alt.Chart(bias)
        .mark_bar(color="#00b894", cornerRadiusEnd=4)
        .encode(
            y=alt.Y("city_name:N", sort="x", title=None),
            x=alt.X("mean_bias_pm25:Q", title="CAMS minus ground truth (µg/m³)"),
            tooltip=[
                alt.Tooltip("city_name:N", title="City"),
                alt.Tooltip("mean_bias_pm25:Q", format=".1f", title="Bias"),
            ],
        )
        .properties(height=360),
        use_container_width=True,
    )
    st.caption("Negative = the model reads lower than the sensors (it under-estimates smog).")

# ------------------------------------------------------------------ Open data (FE-4)
with tab_open:
    st.subheader("Download the data")
    rows = [
        {
            "Table": name,
            "Rows": t["rows"],
            "Parquet": download_link(f"{name}.parquet") or f"data/open/{name}.parquet",
            "CSV": (download_link(f"{name}.csv") or f"data/open/{name}.csv") if t["csv"] else "",
        }
        for name, t in meta["tables"].items()
    ]
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        column_config={
            "Rows": st.column_config.NumberColumn(format="%d"),
            "Parquet": st.column_config.LinkColumn(display_text="Parquet"),
            "CSV": st.column_config.LinkColumn(display_text="CSV"),
        },
    )
    with st.expander("Dataset card: every table and column, sources and licences"):
        st.markdown(readme().split("---", 2)[-1])

st.divider()
st.caption(
    "AirTrace · open-source data engineering project · sources: Open-Meteo/CAMS, "
    "ERA5, OpenAQ, NASA FIRMS · code: github.com/ZoyaJabeen468/AirTrace"
)
_ = (CAT_NAMES, CAT_COLORS)  # exported for other pages
