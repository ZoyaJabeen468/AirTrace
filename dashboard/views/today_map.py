"""The map of the Today page: 20 cities, each with its name, its value and a mark whose shape says
what kind of number it is and whose colour says the air level.

It is Streamlit's own map chart (pydeck). The marks are small drawings, because the chart's plain
circles cannot be half filled or a diamond, and in Urdu the names are drawings too: the chart puts
letters next to each other one by one, which breaks joined writing."""

from __future__ import annotations

import base64

import pandas as pd
import pydeck as pdk
from style import DARK, DARK_COLORS, level

NONE = "#9db0c2"  # a city without a value
BOX = 128  # drawing size of a mark; shown much smaller, so it stays sharp when zoomed
# names that would run into a neighbour: (side, shift right, shift down) in pixels
SIDE = {
    "ISB": ("start", 13, -6), "RWP": ("end", -13, 7), "SKT": ("start", 13, -7),
    "GRW": ("start", 13, 2), "LHE": ("start", 17, -1), "KSR": ("start", 13, 6),
    "SGD": ("end", -13, -7), "FSD": ("end", -13, 4), "PEW": ("end", -13, 3),
    "MDN": ("end", -9, -14), "DIK": ("end", -13, 5), "LRK": ("end", -13, 3),
    "ABT": ("start", 13, -6),
    "BHV": ("end", -13, 4),  # its other side is behind the city panel
}  # fmt: skip
START = ("start", 13, 0)


def _svg(body: str, w: int, h: int) -> str:
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' "
        f"viewBox='0 0 {w} {h}'>{body}</svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def colour(pm: float | None) -> str:
    lv = level(pm)
    return NONE if lv is None else DARK_COLORS[lv]


def mark(shape: str, pm: float | None, chosen: bool = False) -> dict:
    """s = measured (filled), m = partly estimated (half), e = computer estimate (empty),
    p = prediction (open diamond), n = no value (small grey ring)."""
    c, back, mid = colour(pm), DARK["ground"], BOX / 2
    if shape == "p":
        r = 23
        path = f"M{mid} {mid - r}L{mid + r} {mid}L{mid} {mid + r}L{mid - r} {mid}Z"
        halo = f"<path d='{path}' fill='{back}' stroke='{back}' stroke-width='22'/>"
        body = f"<path d='{path}' fill='{back}' stroke='{c}' stroke-width='9'/>"
        ring = f"<path d='{path}' fill='none' stroke='{DARK['ink']}' stroke-width='32'/>"
    else:
        r = 13 if shape == "n" else 20
        circle = f"<circle cx='{mid}' cy='{mid}' r='{r}'"
        fill = c if shape == "s" else back
        halo = f"{circle} fill='{back}' stroke='{back}' stroke-width='22'/>"
        body = f"{circle} fill='{fill}' stroke='{c}' stroke-width='9'/>"
        if shape == "m":
            body += f"<path d='M{mid} {mid - r}A{r} {r} 0 0 0 {mid} {mid + r}Z' fill='{c}'/>"
        ring = f"{circle} fill='none' stroke='{DARK['ink']}' stroke-width='32'/>"
    drawing = (ring if chosen else "") + halo + body
    return {
        "url": _svg(drawing, BOX, BOX), "width": BOX, "height": BOX,
        "anchorX": BOX // 2, "anchorY": BOX // 2,
    }  # fmt: skip


def urdu_label(text: str, side: str) -> dict:
    """A name with its value as a drawing, so that the browser itself joins the letters."""
    w, h = 460, 96
    x, anchor = (6, "end") if side == "start" else (w - 6, "start")  # right-to-left text
    look = (
        "font-family=\"'Noto Nastaliq Urdu','Urdu Typesetting','Segoe UI',Tahoma,sans-serif\" "
        "font-size='39' font-weight='600' direction='rtl' dominant-baseline='middle'"
    )
    body = (
        f"<text x='{x}' y='{h // 2}' text-anchor='{anchor}' {look} fill='{DARK['ink']}' "
        f"stroke='{DARK['ground']}' stroke-width='9' stroke-linejoin='round' "
        f"paint-order='stroke'>{text}</text>"
    )
    return {
        "url": _svg(body, w, h), "width": w, "height": h,
        "anchorX": 0 if side == "start" else w, "anchorY": h // 2,
    }  # fmt: skip


class Deck(pdk.Deck):
    """After a press the chart fades every name that has a colour of its own to 40 %. The colour
    is therefore given to the letters inside the layer, under a name pydeck cannot write."""

    def to_json(self) -> str:
        return super().to_json().replace('"innerProps"', '"_subLayerProps"')


def deck(points: pd.DataFrame, chosen: str, phone: bool, urdu: bool) -> pdk.Deck:
    """points: city_code, lat, lon, name, pm, shape, and the ready words of the tooltip
    (pm_txt, level, what). Worst cities are drawn last, on top."""
    d = points.sort_values("pm", na_position="first").copy()
    d["icon"] = [mark(s, v) for s, v in zip(d["shape"], d["pm"], strict=True)]
    here = d[d["city_code"] == chosen].copy()
    here["icon"] = [mark(s, v, True) for s, v in zip(here["shape"], here["pm"], strict=True)]
    size = 42 if phone else 54
    common = {"get_position": ["lon", "lat"], "size_units": "'pixels'", "get_icon": "icon"}
    layers = [
        # alpha_cutoff: the whole square around a mark can be pressed, not only its line
        pdk.Layer("IconLayer", d, id="cities", get_size=size, pickable=True, alpha_cutoff=-1,
                  **common),
        pdk.Layer("IconLayer", here, id="chosen", get_size=size, pickable=False, **common),
    ]  # fmt: skip
    if not phone:  # on a phone there is no room: the chosen city is named under the map
        side = [SIDE.get(c, START) for c in d["city_code"]]
        d["text"] = d["name"] + "  " + d["pm_txt"]
        d["shift"] = [[x, y] for _, x, y in side]
        d["anchor"] = [a for a, _, _ in side]
        if urdu:  # an id of its own: a layer cannot change its type under the same id
            d["icon"] = [urdu_label(x, a) for x, a in zip(d["text"], d["anchor"], strict=True)]
            layers.append(
                pdk.Layer("IconLayer", d, id="names_ur", get_size=38, get_pixel_offset="shift",
                          pickable=False, **common)
            )  # fmt: skip
        else:
            layers.append(
                pdk.Layer(
                    "TextLayer", d, id="names", get_position=["lon", "lat"], get_text="text",
                    get_size=17, size_units="'pixels'", get_pixel_offset="shift",
                    get_text_anchor="anchor", get_alignment_baseline="'center'",
                    pickable=False,
                    inner_props={"characters": {"getColor": [238, 244, 249]}},
                    font_family="'\"IBM Plex Sans Condensed\", \"Arial Narrow\", sans-serif'",
                    font_weight=600, outline_width=3, outline_color=[7, 17, 28, 255],
                    font_settings={"sdf": True, "fontSize": 64, "buffer": 8, "radius": 16},
                )
            )  # fmt: skip
    view = pdk.ViewState(
        latitude=30.1 if phone else 30.35, longitude=69.2 if phone else 69.4,
        zoom=4.0 if phone else 5.2, min_zoom=3.5, max_zoom=11,
    )  # fmt: skip
    return Deck(
        map_style="dark_no_labels",
        initial_view_state=view,
        # scrolling the page over this large map must not zoom it: the map has + and - buttons
        views=[pdk.View(type="MapView", controller={"scrollZoom": False, "dragRotate": False})],
        layers=layers,
        tooltip={
            "html": "<b>{name}</b><br/><span style='font-size:1.5em;font-weight:600'>"
            "{pm_txt}</span> µg/m³<br/>{level}<br/>{what}",
            "style": {
                "backgroundColor": DARK["ground"],
                "color": DARK["ink"],
                "border": f"1px solid {DARK['edge']}",
                "padding": "10px 14px",
                "fontSize": "15px",
                "lineHeight": "1.9" if urdu else "1.5",
                "direction": "rtl" if urdu else "ltr",
            },
        },
    )
