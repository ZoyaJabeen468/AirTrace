"""Colours, EPA categories and advice shared by the dashboard pages."""

from __future__ import annotations

import altair as alt
import pandas as pd

# Design tokens: every colour of the interface comes from here (theme.py turns them into CSS
# variables, .streamlit/config.toml repeats the ones Streamlit's own widgets need).
TOKENS = {
    "navy": "#0e2238",  # structure: header, national panel
    "navy-2": "#1b3552",
    "ink": "#14263b",  # text
    "ink-2": "#52637a",  # secondary text
    "line": "#d9e0e7",
    "surface": "#ffffff",
    "ground": "#f4f6f8",  # page background
    "sunk": "#eef2f5",
    "teal": "#0b7f77",  # interaction, and forecasts (predictions) only
    "teal-tint": "#e7f3f1",
    "emerald": "#2fb5a2",
}

# US EPA PM2.5 categories (Feb 2024 breakpoints). The colours keep the official AQI order and
# hues (green, yellow, orange, red, purple, maroon) in shades that stay readable on white.
# Colour is never alone: every place it appears also shows the category name.
# (English, Urdu, lower bound, upper bound, colour, text colour on that colour)
CATEGORIES = [
    ("Good", "اچھی", 0.0, 9.0, "#24834f", "#ffffff"),
    ("Moderate", "معتدل", 9.1, 35.4, "#e8bd13", "#14263b"),
    (
        "Unhealthy for sensitive groups",
        "حساس افراد کے لیے غیر صحت بخش",
        35.5,
        55.4,
        "#ea7f1f",
        "#14263b",
    ),
    ("Unhealthy", "غیر صحت بخش", 55.5, 125.4, "#cf3a2c", "#ffffff"),
    ("Very unhealthy", "انتہائی غیر صحت بخش", 125.5, 225.4, "#83409f", "#ffffff"),
    ("Hazardous", "خطرناک", 225.5, 1000.0, "#5c0d26", "#ffffff"),
]
CAT_COLORS = [c[4] for c in CATEGORIES]

# Advice per category. Levels 3-5 must match the alert bot (airtrace.streaming.alerts);
# a test checks that. The dashboard can't import the airtrace package when deployed.
ADVICE = {
    0: ("Air is clean. Enjoy outdoor activities.", "ہوا صاف ہے۔ باہر کی سرگرمیوں سے لطف اٹھائیں۔"),
    1: (
        "Acceptable. Unusually sensitive people should limit long outdoor exertion.",
        "ہوا قابلِ قبول ہے۔ بہت حساس افراد باہر زیادہ دیر مشقت سے گریز کریں۔",
    ),
    2: (
        "Children, older people and people with asthma or heart disease should limit "
        "outdoor exertion.",
        "بچے، بزرگ اور دمہ یا دل کے مریض باہر مشقت کم کریں۔",
    ),
    3: (
        "Limit time outdoors. Wear an N95 mask outside. Keep windows closed.",
        "باہر کم وقت گزاریں۔ باہر جائیں تو N95 ماسک پہنیں۔ کھڑکیاں بند رکھیں۔",
    ),
    4: (
        "Children, older people and anyone with asthma or heart disease should stay indoors. "
        "Avoid outdoor exercise. Wear an N95 mask if you must go out.",
        "بچے، بزرگ اور دمہ یا دل کے مریض گھر کے اندر رہیں۔ باہر ورزش نہ کریں۔ "
        "باہر جانا ضروری ہو تو N95 ماسک پہنیں۔",
    ),
    5: (
        "Everyone should stay indoors. Avoid all outdoor activity. Run an air purifier if you "
        "have one, and seek medical help for breathing difficulty.",
        "سب لوگ گھر کے اندر رہیں اور باہر کی ہر سرگرمی سے گریز کریں۔ ایئر پیوریفائر ہو تو چلائیں، "
        "اور سانس میں دشواری ہو تو فوراً ڈاکٹر سے رجوع کریں۔",
    ),
}

# Model colours: apart from each other for colour-blind readers too (all pairs, OKLab >= 10).
MODEL_COLORS = {"combined": "#0b7f77", "lightgbm": "#2b5fc0", "lstm": "#c9742a", "cams": "#8593a6"}
PERSISTENCE = "#c3ccd6"  # the simple guess every model is compared with
MODEL_NAMES = {
    "combined": ("Our forecast (average of A and B)", "ہماری پیش گوئی (الف اور ب کی اوسط)"),
    "lightgbm": ("Our forecast A (LightGBM)", "ہماری پیش گوئی الف (LightGBM)"),
    "lstm": ("Our forecast B (LSTM)", "ہماری پیش گوئی ب (LSTM)"),
    "cams": ("Computer estimate (CAMS)", "کمپیوٹر اندازہ (CAMS)"),
    "persistence": ("Simple guess: same as today", "سادہ اندازہ: آج جیسا"),
}
# Compare page: up to 4 cities, fixed per city (see compare)
SERIES = ["#2b5fc0", "#c9742a", "#0fa294", "#8a3f73"]
INK = TOKENS["ink"]
INK_2 = TOKENS["ink-2"]
GRID = "#e4e9ee"
FIRE = "#d9622b"  # satellite fires and smoke risk
# one hue, light to dark (hour-of-day chart)
HEAT = ["#eaf1f4", "#8fb3c4", "#35617f", "#0e2238"]
FONT = "IBM Plex Sans, Segoe UI, sans-serif"


def level(pm: float | None) -> int | None:
    if pm is None or pd.isna(pm):
        return None
    for i in range(len(CATEGORIES) - 1, -1, -1):
        if pm >= CATEGORIES[i][2]:
            return i
    return 0


def color_rgb(pm: float | None) -> list[int]:
    lv = level(pm)
    h = ("#9e9e9e" if lv is None else CATEGORIES[lv][4]).lstrip("#")
    return [int(h[i : i + 2], 16) for i in (0, 2, 4)]


def category_bands(y_max: float, names: list[str], title: str) -> alt.Chart:
    """Faint background bands for the EPA categories behind a PM2.5 chart (their names and
    limits are in components.legend, shown under the chart)."""
    bands = pd.DataFrame(
        [
            {"name": names[i], "lo": c[2], "hi": min(c[3], y_max)}
            for i, c in enumerate(CATEGORIES)
            if c[2] < y_max
        ]
    )
    return (
        alt.Chart(bands)
        .mark_rect(opacity=0.13)
        .encode(
            y=alt.Y("lo:Q"),
            y2="hi:Q",
            color=alt.Color(
                "name:N",
                scale=alt.Scale(domain=names, range=CAT_COLORS),
                legend=None,
            ),
            tooltip=[alt.Tooltip("name:N", title=title)],
        )
    )


def chart_theme(chart: alt.Chart) -> alt.Chart:
    """Recessive axes and grid, text in the text inks."""
    return (
        chart.configure(font=FONT, background="transparent")
        .configure_axis(
            gridColor=GRID,
            domainColor=GRID,
            tickColor=GRID,
            labelColor=INK_2,
            titleColor=INK_2,
            labelFontSize=12,
            titleFontSize=12,
            titleFontWeight="normal",
            labelPadding=6,
        )
        .configure_axisTemporal(grid=False)
        .configure_legend(
            columnPadding=18,
            rowPadding=4,
            labelColor=INK,
            titleColor=INK_2,
            labelFontSize=12,
            titleFontSize=12,
            titleFontWeight="normal",
            labelLimit=260,
        )
        .configure_header(labelColor=INK, labelFontSize=13, labelFontWeight="bold")
        .configure_view(strokeWidth=0)
    )
