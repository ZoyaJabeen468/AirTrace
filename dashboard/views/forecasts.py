"""Forecasts (FE-2/FE-3): latest forecasts of every model and the accuracy scorecard."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st
from loader import has, table
from style import MODEL_COLORS, chart_theme
from ui import cat_name, city_names, model_name, season, t


def render() -> None:
    cities = table("cities")
    names = city_names(cities)

    st.info(t("expert_note"), icon="ℹ️")
    st.subheader(t("fc_title"))
    st.markdown(t("fc_intro"))
    if has("forecasts_latest"):
        fc = table("forecasts_latest")
        fc["name"] = fc["city_code"].map(names)
        wide = fc.pivot_table(
            index=["name", "target_date"], columns="model", values="predicted_pm25"
        ).reset_index()
        ours = fc[fc["model"] != "cams"]
        if not ours.empty:  # the days our models forecast; CAMS shown for the same days
            wide = wide[wide["target_date"].isin(ours["target_date"].unique())]
        cfg = {
            "name": t("city"),
            "target_date": st.column_config.DateColumn(t("for_day")),
        }
        for m in ("combined", "lightgbm", "lstm", "cams"):
            if m in wide:
                wide[f"{m}_cat"] = wide[m].map(cat_name)
                # a dash, not "None", where a model has no forecast for that city
                wide[m] = wide[m].map(lambda v: "–" if pd.isna(v) else f"{v:.0f}")
                cfg[m] = st.column_config.TextColumn(model_name(m))
                cfg[f"{m}_cat"] = f"{model_name(m)} · {t('category')}"
        st.dataframe(wide.sort_values(["target_date", "name"]), hide_index=True, column_config=cfg)
        st.caption(t("fc_caption"))
    else:
        st.info(t("no_forecast"))

    st.subheader(t("scorecard"))
    sc = table("forecast_scorecard")
    fset = st.radio(
        t("fc_set"),
        ["backtest", "live"],
        horizontal=True,
        format_func=lambda s: t(s),
    )
    allyear = sc[
        (sc["forecast_set"] == fset) & (sc["city_code"] == "ALL") & (sc["season"] == "All year")
    ].copy()
    if allyear.empty:
        st.warning(t("no_scores"))
        return
    allyear["Model"] = allyear["model"].map(model_name)
    allyear["Horizon"] = allyear["lead_day"].map({1: t("tomorrow"), 2: t("day_after")})
    order = ["persistence", "combined", "lightgbm", "lstm", "cams"]
    order = [m for m in order if m in set(allyear["model"])]
    domain = [model_name(m) for m in order]
    colors = ["#9e9e9e" if m == "persistence" else MODEL_COLORS[m] for m in order]
    chart = (
        alt.Chart(allyear)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            y=alt.Y("Model:N", sort=domain, title=None, axis=alt.Axis(labelLimit=260)),
            x=alt.X("mae:Q", title=t("mae_axis")),
            color=alt.Color("Model:N", scale=alt.Scale(domain=domain, range=colors), legend=None),
            row=alt.Row("Horizon:N", title=None, sort=[t("tomorrow"), t("day_after")]),
            tooltip=[
                "Model",
                "Horizon",
                alt.Tooltip("forecasts:Q"),
                alt.Tooltip("mae:Q", format=".1f", title="MAE"),
                alt.Tooltip("rmse:Q", format=".1f", title="RMSE"),
                alt.Tooltip("skill_vs_persistence_pct:Q", format=".1f", title="Skill %"),
            ],
        )
        .properties(height=130)
    )
    st.altair_chart(chart_theme(chart), use_container_width=True)
    st.caption(t("skill_caption"))

    by = sc[(sc["forecast_set"] == fset) & (sc["model"] != "persistence")]
    models = [m for m in ("combined", "lightgbm", "lstm", "cams") if m in set(by["model"])]
    tab_season, tab_city = st.tabs([t("by_season"), t("by_city")])
    with tab_season:
        s = by[by["city_code"] == "ALL"].assign(season=lambda x: x["season"].map(season))
        s = s.pivot_table(
            index=["season", "lead_day"], columns="model", values="skill_vs_persistence_pct"
        )
        st.dataframe(
            s.reset_index(),
            hide_index=True,
            column_config={
                "season": t("season"),
                "lead_day": t("days_ahead"),
                **{
                    m: st.column_config.NumberColumn(f"{model_name(m)} · skill %", format="%.1f")
                    for m in models
                },
            },
        )
    with tab_city:
        c = by[(by["season"] == "All year") & (by["city_code"] != "ALL")].copy()
        c["name"] = c["city_code"].map(names)
        c = c.pivot_table(index=["name", "lead_day"], columns="model", values="mae")
        st.dataframe(
            c.reset_index(),
            hide_index=True,
            column_config={
                "name": t("city"),
                "lead_day": t("days_ahead"),
                **{
                    m: st.column_config.NumberColumn(f"{model_name(m)} · MAE", format="%.1f")
                    for m in models
                },
            },
        )
