"""Dashboard (Module 9): translations, EPA categories and advice stay in step with the
alert bot, and the streaming alerts archive. Runs without Streamlit's server."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("altair")
pytest.importorskip("streamlit")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))

import i18n  # noqa: E402
import style  # noqa: E402

from airtrace.streaming import alerts  # noqa: E402
from airtrace.streaming.archive import load_alerts  # noqa: E402


def test_every_string_has_english_and_urdu_with_the_same_placeholders():
    for key, (en, ur) in i18n.STR.items():
        assert en.strip() and ur.strip(), key
        assert set(re.findall(r"{(\w+)}", en)) == set(re.findall(r"{(\w+)}", ur)), key
    # Urdu text really is Urdu (Arabic script), not a copy of the English
    assert re.search(r"[\u0600-\u06ff]", i18n.STR["title"][1])


def test_categories_match_the_alert_bot():
    for (_, lower, name_en, name_ur), cat in zip(alerts.LEVELS, style.CATEGORIES, strict=True):
        assert cat[2] == lower
        assert (cat[0], cat[1]) == (name_en, name_ur)


def test_advice_matches_what_the_bot_sends():
    for lv in (3, 4, 5):
        assert style.ADVICE[lv] == (alerts.ADVICE_EN[lv], alerts.ADVICE_UR[lv])


@pytest.mark.parametrize(
    ("pm", "lv"), [(0, 0), (9.0, 0), (9.1, 1), (35.5, 2), (55.5, 3), (125.5, 4), (300, 5)]
)
def test_level_boundaries(pm, lv):
    assert style.level(pm) == lv == alerts.level_of(pm)


def test_missing_values_have_no_level():
    assert style.level(None) is None
    assert style.level(float("nan")) is None
    assert style.color_rgb(None) == [158, 158, 158]


def test_archive_keeps_the_message_and_marks_the_simulated_city():
    raw = {
        "alert_id": "LHE-1",
        "kind": "alert",
        "city_code": "LHE",
        "level": 5,
        "pm25_15min": 226.4,
        "sensors": 4,
        "alert_created_at": "2026-12-12T14:42:37.000+00:00",
        "delivered_at": "2026-12-12T14:42:40.500+00:00",
        "latency_s": 3.5,
        "delivery": "dry_run",
    }
    clear = dict(raw, alert_id="ABT-1", kind="all_clear", city_code="ABT", level=2)
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in (raw, clear)) + "\n\n"
    names = {"LHE": ("Lahore", "لاہور"), "ABT": ("Abbottabad", "ایبٹ آباد")}
    rows = load_alerts(text, run_id="42", smog_city="LHE", names=names)

    assert [r["is_simulated_smog"] for r in rows] == [True, False]
    assert rows[0]["run_id"] == "42"
    assert rows[0]["message_ur"].startswith("🟣 لاہور")
    assert "Lahore air quality: Hazardous" in rows[0]["message_en"]
    assert "not an official advisory" in rows[0]["message_en"]
    assert "Abbottabad" in rows[1]["message_en"] and "ایبٹ آباد" in rows[1]["message_ur"]


def test_health_advice_covers_every_level_in_both_languages():
    import health_text

    assert sorted(health_text.LEVELS) == list(range(len(style.CATEGORIES)))
    urdu = re.compile(r"[\u0600-\u06ff]")
    pairs = [health_text.SOURCE]
    for level in health_text.LEVELS.values():
        assert level["do"], "every level says what to do"
        pairs += [level["who"], *level["do"]]
    for title, points in health_text.TIPS:
        pairs += [title, *points]
    for en, ur in pairs:
        assert en.strip() and urdu.search(ur), en
    # the page must say it is not medical advice
    assert "not medical advice" in health_text.SOURCE[0]


def test_cached_loaders_key_on_the_data_version():
    # Streamlit leaves arguments that start with "_" out of the cache key; the data version
    # must be part of it, or a new publish would not show up.
    import inspect

    import loader

    for fn in (loader._table, loader._readme, loader._hour_by_month):
        params = inspect.signature(getattr(fn, "__wrapped__", fn)).parameters
        assert "data_version" in params, fn


def test_every_smoke_band_has_an_urdu_name_and_none_reuses_an_epa_name():
    bands = ["None", "Low", "Elevated", "High", "Very high"]  # fct_upwind_smoke_daily
    assert set(i18n.BANDS_UR) == set(bands)
    epa = {c[0] for c in style.CATEGORIES}
    assert not set(bands) & epa, "a smoke band must not look like an air-quality category"


def test_data_age_and_stale_limit_match_the_freshness_check():
    from datetime import UTC, datetime

    import loader

    from airtrace.orchestration import freshness

    now = datetime(2026, 12, 16, 12, tzinfo=UTC)
    assert loader.data_age_hours("2026-12-15T10:00:00+00:00", now) == 26
    assert loader.data_age_hours("2026-12-16T10:00:00", now) == 2  # naive = UTC
    assert freshness.LIMITS["published"].total_seconds() / 3600 == loader.STALE_AFTER_HOURS


def test_plain_language_text_is_complete_in_both_languages():
    import i18n

    for key, pair in i18n.STR.items():
        assert len(pair) == 2 and all(p.strip() for p in pair), key
    for entry in i18n.WORDS:
        assert len(entry) == 4 and all(x.strip() for x in entry)
    # pages for everyone avoid data jargon in their titles
    jargon = ("CAMS", "EPA", "MAE", "backtest", "calibrat", "upwind", "reference")
    for page in ("overview", "city", "health", "compare", "fires", "words"):
        assert not any(j.lower() in i18n.STR[f"page_{page}"][0].lower() for j in jargon), page


def test_every_page_has_a_title_and_a_menu_section():
    import i18n

    src = (Path(__file__).resolve().parents[1] / "dashboard" / "frame.py").read_text(
        encoding="utf-8"
    )
    for page in ("overview", "city", "health", "compare", "fires", "words", "forecasts",
                 "reliability", "alerts", "open"):  # fmt: skip
        assert f"page_{page}" in i18n.STR and f'("{page}", ' in src
    assert "section_all" in i18n.STR and "section_expert" in i18n.STR


def test_wind_direction_in_words():
    import ui

    assert [ui.compass(d) for d in (0, 22, 46, 90, 180, 314, 359)] == [
        "North", "North", "North-east", "East", "South", "North-west", "North",
    ]  # fmt: skip
    assert ui.compass(None) == "–"
