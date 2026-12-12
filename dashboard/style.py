"""Colours and small helpers shared by the dashboard pages."""

from __future__ import annotations

import altair as alt
import pandas as pd

# US EPA PM2.5 categories (Feb 2024 breakpoints) with the official AQI colours.
# Colour is never alone: every place it appears also shows the category name.
CATEGORIES = [
    ("Good", 0.0, 9.0, "#00e400"),
    ("Moderate", 9.1, 35.4, "#ffff00"),
    ("Unhealthy for sensitive groups", 35.5, 55.4, "#ff7e00"),
    ("Unhealthy", 55.5, 125.4, "#ff0000"),
    ("Very unhealthy", 125.5, 225.4, "#8f3f97"),
    ("Hazardous", 225.5, 1000.0, "#7e0023"),
]
CAT_NAMES = [c[0] for c in CATEGORIES]
CAT_COLORS = [c[3] for c in CATEGORIES]

# models: fixed categorical order (reference palette slots 1-3); observed = text ink
MODEL_COLORS = {"lightgbm": "#257de0", "lstm": "#f47230", "cams": "#00b894"}
MODEL_NAMES = {
    "lightgbm": "LightGBM (ours)",
    "lstm": "LSTM (ours)",
    "cams": "CAMS (Copernicus)",
    "persistence": "Persistence (tomorrow = today)",
}


def category(pm: float | None) -> str:
    if pm is None or pd.isna(pm):
        return "No data"
    for name, lo, _, _ in reversed(CATEGORIES):
        if pm >= lo:
            return name
    return "Good"


def color_of(pm: float | None) -> list[int]:
    name = category(pm)
    hexes = dict(zip(CAT_NAMES, CAT_COLORS, strict=True))
    h = hexes.get(name, "#9e9e9e").lstrip("#")
    return [int(h[i : i + 2], 16) for i in (0, 2, 4)]


def category_bands(y_max: float) -> alt.Chart:
    """Faint background bands for the EPA categories behind a PM2.5 chart."""
    bands = pd.DataFrame(
        [{"name": n, "lo": lo, "hi": min(hi, y_max)} for n, lo, hi, _ in CATEGORIES if lo < y_max]
    )
    return (
        alt.Chart(bands)
        .mark_rect(opacity=0.12)
        .encode(
            y=alt.Y("lo:Q"),
            y2="hi:Q",
            color=alt.Color(
                "name:N",
                scale=alt.Scale(domain=CAT_NAMES, range=CAT_COLORS),
                legend=alt.Legend(title="EPA category", orient="bottom"),
            ),
            tooltip=[alt.Tooltip("name:N", title="Category")],
        )
    )
