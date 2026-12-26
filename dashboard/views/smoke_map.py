"""The map of the Smoke page: every fire the satellites saw as a pale dot, and the 20 cities as
circles with their smoke risk inside. The chosen city is light and has an arrow that shows where
the wind blows. Built like the map of the Today page (today_map.py)."""

from __future__ import annotations

import pandas as pd
import pydeck as pdk
from style import DARK, FIRE

from views.today_map import BOX, _svg, tip_look

# cities whose circles would cover a neighbour: moved by (right, down) in pixels
SHIFT = {
    "ABT": (12, -16), "ISB": (22, 4), "RWP": (-14, 14), "KSR": (17, 17), "LHE": (2, 2),
    "SKT": (16, -10), "GRW": (-17, -8), "MDN": (-4, -14), "PEW": (-16, 8), "FSD": (-4, 12),
    "SGD": (-8, -4), "LRK": (-10, 2), "SKZ": (10, -4),
}  # fmt: skip


def rgba(colour: str, alpha: int) -> list[int]:
    return [*(int(colour[i : i + 2], 16) for i in (1, 3, 5)), alpha]


def pin(score: str, chosen: bool, small: bool = False) -> dict:
    """A city: a circle with its smoke risk; on phones only a small ring, except the chosen one."""
    mid = BOX / 2
    if small and not chosen:
        body = (
            f"<circle cx='{mid}' cy='{mid}' r='19' fill='{DARK['ink']}' "
            f"stroke='{DARK['ground']}' stroke-width='9'/>"
        )
    else:
        ground, ink, edge = (
            (DARK["ink"], DARK["ground"], DARK["teal"])
            if chosen
            else (DARK["ground"], DARK["ink"], DARK["ink"])
        )
        body = (
            f"<circle cx='{mid}' cy='{mid}' r='{50 if chosen else 42}' fill='{ground}' "
            f"stroke='{edge}' stroke-width='6'/>"
            f"<text x='{mid}' y='{mid + 1}' text-anchor='middle' dominant-baseline='central' "
            f"font-family='Arial, Helvetica, sans-serif' font-size='42' font-weight='700' "
            f"fill='{ink}'>{score}</text>"
        )
    return {"url": _svg(body, BOX, BOX), "width": BOX, "height": BOX,
            "anchorX": BOX // 2, "anchorY": BOX // 2}  # fmt: skip


def wind_arrow(from_deg: float) -> dict:
    """An arrow that ends at the city, coming from where the wind comes (0 = north)."""
    side = 2 * BOX
    body = (
        f"<g transform='rotate({from_deg:.0f} {BOX} {BOX})' fill='none' stroke-linecap='round' "
        "stroke-linejoin='round'>"
        + "".join(
            f"<path d='M{BOX} 8V66M{BOX - 15} 51L{BOX} 67L{BOX + 15} 51' stroke='{c}' "
            f"stroke-width='{w}'/>"
            for c, w in ((DARK["ground"], 17), (DARK["teal"], 8))
        )
        + "</g>"
    )
    return {"url": _svg(body, side, side), "width": side, "height": side,
            "anchorX": BOX, "anchorY": BOX}  # fmt: skip


def deck(
    fires: pd.DataFrame, cities: pd.DataFrame, chosen: str, phone: bool, urdu: bool
) -> pdk.Deck:
    """fires: lat, lon. cities: city_code, lat, lon, score (as text), wind. Both have the words of
    their box: name, line1, line2 (as fields, because the chart shows tags inside them as text)."""
    c = cities.copy()
    c["shift"] = [
        [0, 0] if phone else list(SHIFT.get(code, (0, 0))) for code in c["city_code"]
    ]  # fmt: skip
    c["icon"] = [pin(s, False, phone) for s in c["score"]]
    here = c[c["city_code"] == chosen].copy()
    here["icon"] = [pin(s, True, phone) for s in here["score"]]
    wind = here[here["wind"].notna()].copy()
    wind["icon"] = [wind_arrow(w) for w in wind["wind"]]
    size = 42
    common = {
        "get_position": ["lon", "lat"], "size_units": "'pixels'", "get_icon": "icon",
        "get_pixel_offset": "shift",
    }  # fmt: skip
    # after a press on a city the chart dims every circle to 40 % (102 of 255). The fires are drawn
    # twice at that strength, so they look the same before and after
    dot = {
        "get_position": ["lon", "lat"], "get_fill_color": rgba(FIRE, 102), "get_radius": 1800,
        "radius_min_pixels": 1.5,
    }  # fmt: skip
    layers = [
        pdk.Layer("ScatterplotLayer", fires[["lat", "lon"]], id="glow", pickable=False, **dot),
        pdk.Layer("ScatterplotLayer", fires[["lat", "lon", "name", "line1", "line2"]], id="fires",
                  pickable=True, **dot),
        pdk.Layer("IconLayer", c, id="cities", get_size=size, pickable=True, **common),
        pdk.Layer("IconLayer", wind, id="wind", get_size=2 * size, pickable=False, **common),
        pdk.Layer("IconLayer", here, id="chosen", get_size=size, pickable=False, **common),
    ]  # fmt: skip
    view = pdk.ViewState(
        latitude=30.2 if phone else 30.35, longitude=70.2 if phone else 70.0,
        zoom=3.95 if phone else 4.85, min_zoom=3.5, max_zoom=11,
    )  # fmt: skip
    return pdk.Deck(
        map_style="dark_no_labels",
        initial_view_state=view,
        # scrolling the page over the map must not zoom it: the map has + and - buttons
        views=[pdk.View(type="MapView", controller={"scrollZoom": False, "dragRotate": False})],
        layers=layers,
        tooltip={"html": "<b>{name}</b><br/>{line1}<br/>{line2}", "style": tip_look(urdu)},
    )
