"""The dashboard's look: one set of colours everywhere, readable text, chart settings the browser
accepts, and no interface text outside the translation table."""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

import pytest

pytest.importorskip("altair")
pytest.importorskip("streamlit")
ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "dashboard"
sys.path.insert(0, str(DASH))

import components  # noqa: E402
import style  # noqa: E402
import theme  # noqa: E402
import theme_city  # noqa: E402
import theme_today  # noqa: E402


def _luminance(colour: str) -> float:
    parts = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_streamlit_theme_uses_the_design_colours():
    cfg = tomllib.loads((ROOT / ".streamlit/config.toml").read_text(encoding="utf-8"))["theme"]
    for key, token in {
        "primaryColor": "teal",
        "backgroundColor": "surface",
        "secondaryBackgroundColor": "sunk",
        "textColor": "ink",
        "borderColor": "line",
        "dataframeBorderColor": "line",
        "dataframeHeaderBackgroundColor": "sunk",
    }.items():
        assert cfg[key] == style.TOKENS[token], key


@pytest.mark.parametrize(
    ("text", "ground"),
    [("ink", "surface"), ("ink", "ground"), ("ink-2", "surface"), ("ink-2", "ground"),
     ("ink-2", "sunk"), ("surface", "teal"), ("surface", "navy")],
)  # fmt: skip
def test_text_is_readable_on_its_background(text, ground):
    # 4.5 : 1 is the WCAG AA minimum for normal text
    assert contrast(style.TOKENS[text], style.TOKENS[ground]) >= 4.5


def test_air_level_names_are_readable_on_their_colour():
    for cat in style.CATEGORIES:
        assert contrast(cat[4], cat[5]) >= 4.5, cat[0]


def test_every_css_variable_is_defined():
    css = theme.CSS + theme.CSS_UR
    used = set(re.findall(r"var\(--([\w-]+)", css))
    defined = set(re.findall(r"--([\w-]+)\s*:", css))
    assert used and used <= defined, used - defined


def test_chart_padding_is_given_per_side():
    # a single number passes Python but breaks every chart in the browser
    assert set(components.PADDING) == {"left", "top", "right", "bottom"}


def test_interface_text_comes_from_the_translation_table():
    """No English sentence is written straight into a Streamlit call, where Urdu readers
    would see it untranslated."""
    found = []
    for path in [
        DASH / "app.py",
        DASH / "frame.py",
        DASH / "components.py",
        *(DASH / "views").glob("*.py"),
    ]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            f = getattr(node, "func", None)
            if not (isinstance(f, ast.Attribute) and getattr(f.value, "id", "") == "st"):
                continue
            shown = node.args[:1] if f.attr not in ("columns", "container") else []
            shown += [k.value for k in node.keywords if k.arg in ("label", "help", "placeholder")]
            for a in shown:
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    words = re.sub(r"<[^>]*>|:material/\w+:", "", a.value)
                    both = re.search(r"[\u0600-\u06ff]", words)  # says it in Urdu as well
                    if re.search(r"[A-Za-z]{3}", words) and not both:
                        found.append(f"{path.name}:{node.lineno} st.{f.attr}({a.value[:40]!r})")
    allowed = ("AirTrace", "Language")  # the product name; the switch names both languages
    assert [x for x in found if not any(w in x for w in allowed)] == []


def test_streamlit_accepts_every_icon():
    """Streamlit stops the page on an icon it does not know. A plain symbol did that to the city
    page of partly estimated cities (Larkana, Sukkur), found on 24 Dec 2026."""
    from streamlit.string_util import validate_icon_or_emoji

    seen = 0
    for path in DASH.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            for k in getattr(node, "keywords", []):
                if k.arg in ("icon", "page_icon") and isinstance(k.value, ast.Constant):
                    if isinstance(k.value.value, str):
                        validate_icon_or_emoji(k.value.value)  # raises on an unknown icon
                        seen += 1
    assert seen > 5


def test_urdu_date_with_time_keeps_its_order(monkeypatch):
    import ui

    monkeypatch.setattr(ui, "ur", lambda: True)
    # day, month, then the time isolated: without the marks a browser shows the month last
    assert re.fullmatch(r"\u206724 \S+ \u206613:00\u2069\u2069", ui.pkt("2026-12-24 08:00"))


def test_the_language_switch_makes_room_for_streamlits_own_buttons():
    """On the public site (not on a laptop) Streamlit puts "Fork" and a GitHub button at the top
    right, where our switch stands: they once lay over the word for Urdu."""
    room = r":root:has\(\[data-testid=\"stToolbarActionButton\"\]\) \{--tools: 5\.6rem;\}"
    assert re.search(r"@media \(min-width: 768px\) \{\s*" + room, theme_today.CSS_TODAY)
    assert "right: calc(4rem + var(--tools));" in theme_today.CSS_TODAY
    phone = theme_today.CSS_TODAY.split("@media (max-width: 767px) {", 1)[1]
    assert re.search(r"stToolbarActions\"\] \{display: none;\}", phone)
    for css in (theme_today.CSS_TODAY, theme_today.CSS_TODAY_UR, theme_city.CSS_CITY):
        assert "calc(14rem + var(--tools))" in css
    assert "calc(13rem + var(--tools))" in theme_today.CSS_TODAY
