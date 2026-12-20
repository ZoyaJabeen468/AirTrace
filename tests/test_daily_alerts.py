"""Fix 6: daily smog alerts (rules, deduplication, messages, feed, sending)."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from airtrace.publish import daily_alerts as da

MORNING = datetime(2026, 12, 20, 3, 30, tzinfo=UTC)  # 08:30 in Pakistan
EVENING = datetime(2026, 12, 20, 14, 0, tzinfo=UTC)  # 19:00 in Pakistan


def write_open(folder: Path, lhe=(170.0, 180.0), isb=(40.0, 60.0), khi_cams=(50.0, 50.0)):
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {"city_code": ["LHE", "ISB", "KHI"], "city_name": ["Lahore", "Islamabad", "Karachi"],
         "city_name_ur": ["لاہور", "اسلام آباد", "کراچی"]}
    ).to_parquet(folder / "cities.parquet")  # fmt: skip
    days = pd.date_range("2026-12-13", "2026-12-19")
    daily = pd.DataFrame(
        [{"city_code": c, "local_date": d, "hours_with_pm25": 24, "pm25_mean": 50.0,
          "pm25_best_mean": 50.0 * (2 if c == "KHI" else 1)} for c in ("LHE", "ISB", "KHI")
         for d in days]
    )  # fmt: skip
    daily.to_parquet(folder / "city_daily.parquet")
    rows = []
    for code, vals in (("LHE", lhe), ("ISB", isb)):
        for model in ("combined", "lightgbm", "cams"):
            for k, day in enumerate(("2026-12-20", "2026-12-21")):
                v = vals[k] if model == "combined" else 10.0  # only `combined` must be used
                rows.append({"model": model, "city_code": code, "target_date": day,
                             "predicted_pm25": v})  # fmt: skip
    for k, day in enumerate(("2026-12-20", "2026-12-21")):  # Karachi: CAMS only
        rows.append({"model": "cams", "city_code": "KHI", "target_date": day,
                     "predicted_pm25": khi_cams[k]})  # fmt: skip
    pd.DataFrame(rows).to_parquet(folder / "forecasts_latest.parquet")
    return folder


def by_city(feed):
    return {a["city_code"]: a for a in feed["alerts"] if a["id"] in feed["new_in_this_run"]}


def test_alerts_only_unhealthy_days_and_use_our_forecast(tmp_path):
    feed = da.build(write_open(tmp_path), MORNING, [])
    a = by_city(feed)
    assert set(a) == {"LHE", "ISB", "KHI"}
    assert [d["day"] for d in a["ISB"]["days"]] == ["2026-12-21"]  # 40 today is not unhealthy
    assert a["LHE"]["days"][0]["pm25"] == 170.0 and a["LHE"]["level"] == 4
    assert "tomorrow: Very unhealthy (180)" in a["LHE"]["message_en"]
    assert "کل" in a["LHE"]["message_ur"]


def test_cities_without_forecast_use_corrected_cams_and_say_so(tmp_path):
    a = by_city(da.build(write_open(tmp_path), MORNING, []))["KHI"]
    assert a["days"][0]["pm25"] == 100.0  # CAMS 50 x Karachi's recent ratio 2
    assert "Computer estimate" in a["message_en"] and "کمپیوٹر" in a["message_ur"]


def test_each_city_and_day_is_announced_once_unless_it_gets_worse(tmp_path):
    first = da.build(write_open(tmp_path), MORNING, [])
    later = MORNING.replace(hour=4)
    again = da.build(write_open(tmp_path), later, first["alerts"])
    assert again["new_in_this_run"] == []
    worse = da.build(write_open(tmp_path, lhe=(170.0, 260.0)), later, first["alerts"])
    new = by_city(worse)
    assert set(new) == {"LHE"} and [d["day"] for d in new["LHE"]["days"]] == ["2026-12-21"]
    assert new["LHE"]["level"] == 5


def test_evening_run_only_announces_tomorrow(tmp_path):
    a = by_city(da.build(write_open(tmp_path), EVENING, []))
    assert all(d["day"] == "2026-12-21" for x in a.values() for d in x["days"])


def test_feed_files_are_valid(tmp_path):
    folder = write_open(tmp_path)
    da.write(folder, da.build(folder, MORNING, []))
    feed = json.loads((folder / "alerts_daily.json").read_text(encoding="utf-8"))
    assert len(feed["alerts"]) == 3 and feed["outlook"]
    root = ET.fromstring((folder / "alerts.xml").read_text(encoding="utf-8"))
    assert len(root.findall("./channel/item")) == 3


def test_send_posts_one_message_per_city_plus_a_summary(tmp_path, monkeypatch):
    folder = write_open(tmp_path)
    da.write(folder, da.build(folder, MORNING, []))
    posted = []
    monkeypatch.setattr(da, "post_ntfy", lambda topic, title, body, level: posted.append(topic))
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert da.send(folder, dry_run=False) == 0
    assert sorted(posted) == sorted(
        ["airtrace-pk-lahore", "airtrace-pk-islamabad", "airtrace-pk-karachi", "airtrace-pk"]
    )
    posted.clear()
    assert da.send(folder, dry_run=True) == 0 and posted == []


def test_dashboard_topic_names_match_the_sender():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
    from views import notify

    for name in ("Lahore", "Dera Ismail Khan", "Rawalpindi"):
        assert f"{notify.PREFIX}-{notify.slug(name)}" == da.topic(name)
