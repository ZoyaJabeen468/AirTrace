"""Charts used on more than one page."""

from __future__ import annotations

import altair as alt
import pandas as pd
from style import INK, category_bands, chart_theme
from ui import cat_names, t


def pm_trend(d: pd.DataFrame) -> alt.Chart:
    """CAMS and ground-sensor daily PM2.5 for one city over the EPA bands, with a crosshair."""
    long = d.melt(
        id_vars="local_date",
        value_vars=["pm25_mean", "sensor_pm25_mean"],
        var_name="series",
        value_name="pm25",
    ).dropna()
    names = {"pm25_mean": t("cams_model"), "sensor_pm25_mean": t("ground_sensors")}
    long["series"] = long["series"].map(names)
    y_max = max(60.0, float(long["pm25"].max() if len(long) else 0) * 1.05)
    hover = alt.selection_point(fields=["local_date"], nearest=True, on="pointerover", empty=False)
    domain = list(names.values())
    lines = (
        alt.Chart(long)
        .mark_line(strokeWidth=2)
        .encode(
            x=alt.X("local_date:T", title=None),
            y=alt.Y("pm25:Q", title=t("pm25_axis"), scale=alt.Scale(domain=[0, y_max])),
            color=alt.Color(
                "series:N",
                scale=alt.Scale(domain=domain, range=["#00b894", INK]),
                legend=alt.Legend(title=None, orient="top"),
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
                alt.Tooltip("local_date:T", title=t("day")),
                alt.Tooltip("series:N", title=" "),
                alt.Tooltip("pm25:Q", format=".0f", title=t("pm25")),
            ],
        )
        .add_params(hover)
    )
    bands = category_bands(y_max, cat_names(), t("category"))
    return chart_theme(
        alt.layer(bands, lines, rule).resolve_scale(color="independent").properties(height=320)
    )
