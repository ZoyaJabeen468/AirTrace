"""Charts used on more than one page."""

from __future__ import annotations

import altair as alt
import pandas as pd
import provenance as pv
from components import time_axis
from style import INK, MODEL_COLORS, category_bands
from ui import cat_names, prov_label, t

# P0-2: where each day's number came from. Filled = sensors, grey = partly estimated,
# white with an outline = computer estimate. Shape and words, not colour alone.
KIND_STYLE = {"sensor": INK, "mixed": "#9fb0c1", "estimated": "#ffffff"}


def pm_trend(d: pd.DataFrame, start=None, end=None) -> alt.Chart:
    """Our daily PM2.5 for one city (a dot per day saying where it came from, a gap where
    there is no data) and the raw CAMS model to compare, over the EPA bands."""
    start = start if start is not None else d["local_date"].min()
    end = end if end is not None else d["local_date"].max()
    pts = pv.trend_points(d, start, end)  # every day; missing days stay empty
    pts["data"] = pts["pm25_provenance"].map(prov_label)
    cams = pts[["local_date"]].merge(d[["local_date", "pm25_mean"]], on="local_date", how="left")
    best_name, cams_name = t("best_estimate"), t("cams_model")
    line_df = pd.concat(
        [
            pts.assign(series=best_name, pm25=pts["pm25_best_mean"])[
                ["local_date", "series", "pm25"]
            ],
            cams.assign(series=cams_name, pm25=cams["pm25_mean"])[["local_date", "series", "pm25"]],
        ]
    )
    kinds = {"sensor": t("kind_sensor"), "mixed": t("kind_mixed"), "estimated": t("kind_estimated")}
    dots = pts[pts["group"].isin(kinds)].copy()
    dots["kind"] = dots["group"].map(kinds)
    y_top = pd.concat([line_df["pm25"], pd.Series([0.0])]).max()
    y_max = max(60.0, float(y_top) * 1.05)
    hover = alt.selection_point(fields=["local_date"], nearest=True, on="pointerover", empty=False)
    # invalid=None: an empty day breaks the line instead of being bridged
    lines = (
        alt.Chart(line_df)
        .mark_line(invalid=None)
        .encode(
            x=alt.X("local_date:T", title=None, axis=time_axis(len(pts))),
            y=alt.Y("pm25:Q", title=t("pm25_axis"), scale=alt.Scale(domain=[0, y_max])),
            color=alt.Color(
                "series:N",
                scale=alt.Scale(domain=[best_name, cams_name], range=[INK, MODEL_COLORS["cams"]]),
                legend=alt.Legend(title=None, orient="top", symbolStrokeWidth=3),
            ),
            strokeWidth=alt.condition(alt.datum.series == best_name, alt.value(2), alt.value(1.5)),
        )
    )
    points = (
        alt.Chart(dots)
        .mark_point(
            filled=True, size=28 if len(pts) <= 180 else 12, stroke=INK, strokeWidth=1, opacity=1
        )
        .encode(
            x="local_date:T",
            y="pm25_best_mean:Q",
            fill=alt.Fill(
                "kind:N",
                scale=alt.Scale(
                    domain=list(kinds.values()),
                    range=[KIND_STYLE[k] for k in kinds],
                ),
                legend=alt.Legend(title=None, orient="top", symbolSize=70),
            ),
        )
    )
    rule = (
        alt.Chart(pts)
        .mark_rule(color="#8593a6")
        .encode(
            x="local_date:T",
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
            tooltip=[
                alt.Tooltip("local_date:T", title=t("day")),
                alt.Tooltip("pm25_best_mean:Q", format=".0f", title=t("pm25")),
                alt.Tooltip("data:N", title=t("data_col")),
            ],
        )
        .add_params(hover)
    )
    bands = category_bands(y_max, cat_names(), t("category"))
    return (
        alt.layer(bands, lines, points, rule)
        .resolve_scale(color="independent", fill="independent")
        .properties(height=340)
    )
