"""Data reliability (FE-3): monthly source scores and how far off CAMS is."""

from __future__ import annotations

import altair as alt
import streamlit as st
from loader import table
from style import chart_theme
from ui import city_names, ltr, month_label, t


def render() -> None:
    st.info(t("expert_note"), icon="ℹ️")
    cities = table("cities")
    names = city_names(cities)
    relia = table("source_reliability")
    scored = relia[relia["reliability_score"].notna()]
    last_month = scored["month"].max()
    lm = scored[scored["month"] == last_month]

    st.subheader(t("rel_title", month=month_label(last_month)))
    st.caption(t("rel_caption"))
    cols = st.columns(3)
    for col, (stype, key) in zip(
        cols,
        [("reference", "reference"), ("low_cost", "low_cost"), ("model", "cams_model")],
        strict=True,
    ):
        label = t(key)
        part = lm[lm["source_type"] == stype]
        if part.empty:  # e.g. the reference monitors stopped reporting: show their last month
            older = scored[scored["source_type"] == stype]
            if not older.empty:
                part = older[older["month"] == older["month"].max()]
                label = t("last_data", label=label, month=month_label(part["month"].iloc[0]))
        col.metric(
            label,
            "–" if part.empty else ltr(f"{part['reliability_score'].mean():.0f} / 100"),
            help=t("n_sources", n=len(part)),
        )

    by_city = (
        lm.groupby(["city_code", "source_type"], as_index=False)["reliability_score"]
        .mean()
        .pivot(index="city_code", columns="source_type", values="reliability_score")
        .reset_index()
    )
    by_city["name"] = by_city["city_code"].map(names)
    show = ["name"] + [c for c in ("low_cost", "model", "reference") if c in by_city]
    bar = {"min_value": 0, "max_value": 100, "format": "%.0f"}
    st.dataframe(
        by_city[show],
        hide_index=True,
        column_config={
            "name": t("city"),
            "low_cost": st.column_config.ProgressColumn(t("low_cost"), **bar),
            "model": st.column_config.ProgressColumn(t("cams_model"), **bar),
            "reference": st.column_config.ProgressColumn(t("reference"), **bar),
        },
    )

    st.subheader(t("bias_title"))
    bias = (
        scored[scored["source_type"] == "model"]
        .groupby("city_code", as_index=False)["mean_bias_pm25"]
        .mean()
    )
    bias["name"] = bias["city_code"].map(names)
    chart = (
        alt.Chart(bias)
        .mark_bar(color="#00b894", cornerRadiusEnd=4)
        .encode(
            y=alt.Y("name:N", sort="x", title=None),
            x=alt.X("mean_bias_pm25:Q", title=t("bias_axis")),
            tooltip=[
                alt.Tooltip("name:N", title=t("city")),
                alt.Tooltip("mean_bias_pm25:Q", format=".1f", title="µg/m³"),
            ],
        )
        .properties(height=380)
    )
    st.altair_chart(chart_theme(chart), use_container_width=True)
    st.caption(t("bias_caption"))
