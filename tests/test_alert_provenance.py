"""P0.3 alert transparency (approach B): where a smog alert uses our forecast, the alert feed
carries the input provenance recorded when that forecast was issued, and the banner, the
"Get alerts" page and the city page say when it was made from out-of-date, incomplete or
unavailable inputs. The alert calculation itself (values, levels, source choice, repeat
rules, CAMS multipliers) must be exactly what it was."""

from __future__ import annotations

import html
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from airtrace.publish import daily_alerts as da

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

DASH = Path(__file__).resolve().parents[1] / "dashboard"
sys.path.insert(0, str(DASH))

import forecast_rules as fr  # noqa: E402

# the dashboard shows only today and later (Pakistan time), so the fixture uses real dates
TODAY = (datetime.now(UTC) + timedelta(hours=5)).date()
NOW = datetime.combine(TODAY, datetime.min.time(), UTC) + timedelta(hours=3, minutes=30)
ISSUE = TODAY - timedelta(days=1)
NEW = {"forecast_input_day_status", "forecast_truth_latest_date", "forecast_truth_age_days",
       "forecast_issued_at_utc", "forecast_input_note"}  # fmt: skip

# city: (combined forecast today, tomorrow), (status, truth age); KHI has CAMS only
CITIES = {
    "FSD": ((200.0, 210.0), ("stale", 16)),
    "LHE": ((170.0, 180.0), ("complete", 0)),
    "RWP": ((120.0, 130.0), ("partial", 1)),
    "KSR": ((115.0, 118.0), ("stale", 2)),  # exactly 2 days old: "dated"
    "LRK": ((100.0, 110.0), ("unavailable", None)),
    "PEW": ((90.0, 95.0), ("not_recorded", None)),
}
NAMES = {"FSD": ("Faisalabad", "فیصل آباد"), "LHE": ("Lahore", "لاہور"),
         "RWP": ("Rawalpindi", "راولپنڈی"), "KSR": ("Kasur", "قصور"),
         "LRK": ("Larkana", "لاڑکانہ"), "PEW": ("Peshawar", "پشاور"),
         "KHI": ("Karachi", "کراچی")}  # fmt: skip


def write_open(folder: Path, provenance: bool = True, cities=CITIES) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {"city_code": list(NAMES), "city_name": [n[0] for n in NAMES.values()],
         "city_name_ur": [n[1] for n in NAMES.values()]}
    ).to_parquet(folder / "cities.parquet")  # fmt: skip
    days = pd.date_range(end=pd.Timestamp(ISSUE), periods=7)
    pd.DataFrame(
        [{"city_code": c, "local_date": d, "hours_with_pm25": 24, "pm25_mean": 50.0,
          "pm25_best_mean": 100.0 if c == "KHI" else 50.0} for c in NAMES for d in days]
    ).to_parquet(folder / "city_daily.parquet")  # fmt: skip
    rows = []
    for code, (vals, (status, age)) in cities.items():
        for k, day in enumerate((TODAY, TODAY + timedelta(days=1))):
            for model in ("combined", "lightgbm", "lstm", "cams"):
                row = {
                    "model": model, "city_code": code, "issue_date": ISSUE,
                    "target_date": day, "lead_day": k + 1,
                    "predicted_pm25": vals[k] if model == "combined" else 40.0,
                }  # fmt: skip
                if provenance:
                    ours = model != "cams"
                    recorded = ours and status != "not_recorded"
                    row |= {
                        "issued_at_utc": pd.Timestamp(NOW) if ours else None,
                        "truth_latest_date": (
                            ISSUE - timedelta(days=age) if recorded and age is not None else None
                        ),
                        "truth_age_days": age if recorded else None,
                        "input_day_status": status if ours else None,
                    }
                rows.append(row)
    for k, day in enumerate((TODAY, TODAY + timedelta(days=1))):
        rows.append({"model": "cams", "city_code": "KHI", "issue_date": TODAY,
                     "target_date": day, "lead_day": k + 1, "predicted_pm25": 50.0})  # fmt: skip
    f = pd.DataFrame(rows)
    if provenance:
        f["truth_age_days"] = f["truth_age_days"].astype("Int64")
        f["truth_latest_date"] = pd.to_datetime(f["truth_latest_date"])
    f.to_parquet(folder / "forecasts_latest.parquet")
    return folder


def strip(rows):
    return [{k: v for k, v in r.items() if k not in NEW} for r in rows]


def calc(feed):
    """Everything the alert calculation decides (not the wording)."""
    return {
        "outlook": strip(feed["outlook"]),
        "new": feed["new_in_this_run"],
        "alerts": [
            {**{k: v for k, v in a.items() if k not in ("message_en", "message_ur")},
             "days": strip(a["days"])}
            for a in feed["alerts"]
        ],
    }  # fmt: skip


def row(feed, code, day=TODAY):
    return next(o for o in feed["outlook"] if o["city_code"] == code and o["day"] == str(day))


def new_alert(feed, code):
    return next(a for a in feed["alerts"] if a["city_code"] == code)


@pytest.fixture
def built(tmp_path):
    with_p = da.build(write_open(tmp_path / "new"), NOW, [])
    without = da.build(write_open(tmp_path / "old", provenance=False), NOW, [])
    return with_p, without


# ---------------------------------------------------------------- the calculation is unchanged


def test_values_levels_sources_and_cities_are_identical(built):
    with_p, without = built
    assert calc(with_p) == calc(without)
    assert {a["city_code"] for a in with_p["alerts"]} == set(NAMES)  # every city alerts
    assert row(with_p, "FSD")["pm25"] == 200.0 and row(with_p, "FSD")["level"] == 4
    assert row(with_p, "FSD")["source"] == "forecast"  # still used, not excluded


def test_messages_only_gain_a_note(built):
    """Before the note, every message is word for word what it was (the exact comparison
    with the previous code is in the P0.3 report: old message = prefix of new)."""
    with_p, without = built
    for a, b in zip(without["alerts"], with_p["alerts"], strict=True):
        assert b["message_en"].split(" Note:")[0] == a["message_en"].split(" Note:")[0]
        assert b["message_ur"].split(" نوٹ:")[0] == a["message_ur"].split(" نوٹ:")[0]


def test_repeat_suppression_is_unchanged(tmp_path):
    folder = write_open(tmp_path)
    first = da.build(folder, NOW, [])
    again = da.build(folder, NOW + timedelta(hours=1), first["alerts"])
    assert again["new_in_this_run"] == []
    worse = dict(CITIES, FSD=((200.0, 300.0), ("stale", 16)))
    later = da.build(write_open(tmp_path, cities=worse), NOW + timedelta(hours=1), first["alerts"])
    assert [new_alert(later, "FSD")["days"][0]["day"]] == [str(TODAY + timedelta(days=1))]
    assert new_alert(later, "FSD")["level"] == 5


def test_corrected_cams_rows_keep_their_values_and_get_no_forecast_fields(built):
    with_p, without = built
    khi = [o for o in with_p["outlook"] if o["city_code"] == "KHI"]
    assert khi == [o for o in without["outlook"] if o["city_code"] == "KHI"]
    assert all(o["source"] == "corrected_cams" and not (NEW & set(o)) for o in khi)
    assert {o["pm25"] for o in khi} == {100.0} and {o["multiplier"] for o in khi} == {2.0}
    assert "Note:" not in new_alert(with_p, "KHI")["message_en"]


# ---------------------------------------------------------------- the provenance and notes


def test_stale_forecast_rows_carry_their_provenance_and_a_warning(built):
    r = row(built[0], "FSD")
    assert r["forecast_input_day_status"] == "stale"
    assert r["forecast_truth_age_days"] == 16
    assert r["forecast_truth_latest_date"] == str(ISSUE - timedelta(days=16))
    assert r["forecast_issued_at_utc"].startswith(NOW.strftime("%Y-%m-%dT%H:%M"))
    assert "without recent qualifying sensor data" in r["forecast_input_note"]
    assert "16 days old" in r["forecast_input_note"]
    a = new_alert(built[0], "FSD")
    assert all(d["forecast_input_day_status"] == "stale" for d in a["days"])
    assert "without recent qualifying sensor data" in a["message_en"]
    assert "تازہ قابلِ اعتماد سینسر ڈیٹا کے بغیر" in a["message_ur"]
    assert "not a measurement" in a["message_en"] and "پیمائش نہیں" in a["message_ur"]


@pytest.mark.parametrize(
    ("code", "en", "ur"),
    [
        ("LRK", "required input data was unavailable", "دستیاب نہ ہونے"),
        ("RWP", "before a complete day's input data", "پورے دن کا ان پٹ ڈیٹا آنے سے پہلے"),
        ("KSR", "sensor data 2 days old", "2 دن پرانے سینسر ڈیٹا"),
    ],
)
def test_unavailable_partial_and_dated_rows_say_so(built, code, en, ur):
    assert en in row(built[0], code)["forecast_input_note"]
    a = new_alert(built[0], code)
    assert en in a["message_en"] and ur in a["message_ur"]


def test_complete_rows_get_no_note(built):
    r = row(built[0], "LHE")
    assert r["forecast_input_day_status"] == "complete" and r["forecast_input_note"] is None
    assert "Note:" not in new_alert(built[0], "LHE")["message_en"]


def test_not_recorded_is_never_called_stale(built):
    r = row(built[0], "PEW")
    assert r["forecast_input_day_status"] == "not_recorded"
    assert r["forecast_truth_latest_date"] is None and r["forecast_truth_age_days"] is None
    assert "not recorded" in r["forecast_input_note"]
    note = r["forecast_input_note"]
    assert "stale" not in note and "without recent" not in note


def test_forecast_files_without_provenance_still_work(built):
    without = built[1]
    ours = [o for o in without["outlook"] if o["source"] == "forecast"]
    assert ours and {o["forecast_input_day_status"] for o in ours} == {"not_recorded"}
    assert all(o["forecast_truth_age_days"] is None for o in ours)


def test_provenance_comes_from_the_forecast_not_from_todays_sensors(tmp_path):
    """Fresh observations in city_daily must not turn a stale forecast into a fresh one."""
    folder = write_open(tmp_path)
    daily = pd.read_parquet(folder / "city_daily.parquet")
    daily["sensor_check"] = "corroborated"
    daily["cams_city_ratio"] = 1.0
    daily["cams_national_ratio"] = 1.0
    daily.to_parquet(folder / "city_daily.parquet")
    assert row(da.build(folder, NOW, []), "FSD")["forecast_input_day_status"] == "stale"


def test_an_earlier_alert_keeps_the_provenance_it_was_sent_with(tmp_path):
    first = da.build(write_open(tmp_path), NOW, [])
    better = dict(CITIES, FSD=((200.0, 300.0), ("complete", 0)))
    folder = write_open(tmp_path, cities=better)
    later = da.build(folder, NOW + timedelta(hours=12), first["alerts"])
    fsd = [a for a in later["alerts"] if a["city_code"] == "FSD"]
    assert [d["forecast_input_day_status"] for a in fsd for d in a["days"]] == [
        "complete", "stale", "stale"  # the new alert, then the first one as it was sent
    ]  # fmt: skip


def test_history_from_before_this_change_is_kept_as_it_was(tmp_path):
    old = {"id": "FSD-x", "code": "FSD-2612200815", "issued_at_utc": NOW.isoformat(),
           "city_code": "FSD", "level": 4, "days": [{"day": str(TODAY), "pm25": 200.0,
           "level": 4, "source": "forecast"}], "title": "t", "message_en": "m",
           "message_ur": "m", "topic": "x"}  # fmt: skip
    feed = da.build(write_open(tmp_path), NOW, [old])
    assert old in feed["alerts"]  # not rewritten, no provenance invented


@pytest.mark.parametrize(
    ("status", "age"),
    [
        ("complete", 0),
        ("partial", 1),
        ("partial", 0),
        ("stale", 2),
        ("stale", 3),
        ("stale", 16),
        ("stale", None),
        ("unavailable", None),
        ("not_recorded", None),
        (None, None),
        ("odd", 0),
    ],  # fmt: skip
)
def test_feed_and_website_classify_the_same_way(status, age):
    assert da.input_state(status, age) == fr.display_state("combined", status, age)


# ---------------------------------------------------------------- the three dashboard places


@pytest.fixture(scope="module")
def feed_files(tmp_path_factory):
    folder = write_open(tmp_path_factory.mktemp("open"))
    feed = da.build(folder, NOW, [])
    (folder / "feed.json").write_text(json.dumps(feed, ensure_ascii=False), encoding="utf-8")
    return str(folder)


def page_script(dash: str, folder: str, page: str, code: str, lang: str):
    import json
    import sys
    from pathlib import Path

    import pandas as pd
    import streamlit as st

    sys.path.insert(0, dash)
    st.session_state["lang"] = lang
    import views.city as city
    import views.notify as notify
    from ui import city_names

    f = Path(folder)
    feed = json.loads((f / "feed.json").read_text(encoding="utf-8"))
    cities = pd.read_parquet(f / "cities.parquet")
    if page == "banner":
        st.warning(notify.banner_text(notify.outlook(feed), city_names(cities)) or "")
    elif page == "notify":
        notify.alerts = lambda: feed
        notify.table = lambda name: cities
        notify.base_url = lambda: None
        notify.render()
    else:
        fc = pd.read_parquet(f / "forecasts_latest.parquet")
        fc["target_date"] = pd.to_datetime(fc["target_date"])
        latest = pd.Timestamp(fc["target_date"].min())
        city.forecast_section(fc, code, latest, *city.alert_rows(notify.outlook(feed), code))


def render(folder, page, code="", lang="en"):
    at = AppTest.from_function(
        page_script,
        kwargs={"dash": str(DASH), "folder": folder, "page": page, "code": code, "lang": lang},
    )
    at.run(timeout=30)
    assert not at.exception, at.exception
    return html.unescape(" ".join(
        [m.value for m in at.markdown] + [w.value for w in at.warning]
        + [c.value for c in at.caption]
    ))  # fmt: skip


def test_banner_labels_the_worst_city_and_counts_limited_forecasts(feed_files):
    text = render(feed_files, "banner")
    assert "Faisalabad (200, our forecast, made without recent sensor data)" in text
    # FSD stale, RWP partial, KSR 2 days old, LRK unavailable
    assert "For 4 of these cities the outlook uses our forecast made from" in text


def test_get_alerts_page_explains_each_city(feed_files):
    text = render(feed_files, "notify")
    assert "without recent qualifying sensor data" in text  # FSD
    assert "before a complete day's input data was available" in text  # RWP
    assert "required input data was unavailable" in text  # LRK
    assert "sensor data 2 days old" in text  # KSR
    assert "was not recorded for the forecast behind this outlook" in text  # PEW
    assert text.count("⚠️") == 4  # not for complete, not for not_recorded


def test_city_page_shows_the_alert_value_under_a_withheld_forecast(feed_files):
    text = render(feed_files, "city", "FSD")
    assert "temporarily withheld" in text  # our forecast, as in Step 2
    assert "Value used in the smog-alert outlook (our forecast): <b>200</b>" in text
    assert "smog alerts still use our forecast here" in text
    assert "without recent qualifying sensor data" in text


def test_city_page_for_a_complete_city_adds_no_warning(feed_files):
    text = render(feed_files, "city", "LHE")
    assert "<b>170</b>" in text and "Value used in the smog-alert outlook" not in text
    assert "⚠️" not in text and "uses this forecast" not in text


@pytest.mark.parametrize(
    ("code", "banner_bit", "page_bit"),
    [
        ("FSD", "made without recent sensor data", "without recent qualifying sensor data"),
        ("RWP", "made before a full day's data", "before a complete day's input data"),
    ],
)
def test_banner_page_and_city_page_agree(tmp_path, code, banner_bit, page_bit):
    """Make the city the worst one, so the banner names it; all three must say the same."""
    worst = dict(CITIES)
    worst[code] = ((400.0, 400.0), CITIES[code][1])
    folder = write_open(tmp_path, cities=worst)
    feed = da.build(folder, NOW, [])
    (folder / "feed.json").write_text(json.dumps(feed, ensure_ascii=False), encoding="utf-8")
    name = NAMES[code][0]
    assert f"{name} (400, our forecast, {banner_bit})" in render(str(folder), "banner")
    assert page_bit in render(str(folder), "notify")
    assert page_bit in render(str(folder), "city", code)


def test_urdu_pages(feed_files):
    assert "ہماری پیش گوئی، تازہ سینسر ڈیٹا کے بغیر بنی" in render(feed_files, "banner", lang="ur")
    assert "تازہ قابلِ اعتماد سینسر ڈیٹا کے بغیر بنی" in render(feed_files, "notify", lang="ur")
    city = render(feed_files, "city", "FSD", lang="ur")
    assert "اسموگ الرٹ کے اندازے میں استعمال شدہ عدد" in city


def test_feed_from_before_this_change_renders(tmp_path):
    folder = write_open(tmp_path)
    feed = da.build(folder, NOW, [])
    for o in feed["outlook"]:
        for k in NEW:
            o.pop(k, None)
    (folder / "feed.json").write_text(json.dumps(feed, ensure_ascii=False), encoding="utf-8")
    banner = render(str(folder), "banner")
    assert "Faisalabad (200)" in banner and "of these cities" not in banner  # nothing claimed
    assert "was not recorded" in render(str(folder), "notify")
