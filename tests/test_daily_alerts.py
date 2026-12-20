"""Fix 6: daily smog alerts (rules, deduplication, messages, feed, sending)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
import requests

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


class FakeNtfy:
    """Stands in for requests.post: records every call, answers with `status`."""

    def __init__(self, status=200, error=None):
        self.status, self.error, self.calls = status, error, []

    def __call__(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers or {}})
        if self.error:
            raise self.error
        return SimpleNamespace(status_code=self.status)

    def topics(self):
        return sorted(c["json"]["topic"] for c in self.calls)


ALL_TOPICS = sorted(
    ["airtrace-pk-lahore", "airtrace-pk-islamabad", "airtrace-pk-karachi", "airtrace-pk"]
)
TOKEN = "tk_unit-test-not-a-real-token-0000"


@pytest.fixture
def sender(tmp_path, monkeypatch):
    """A built feed with 3 new city alerts, clean ntfy settings and no Telegram."""
    for name in ("NTFY_URL", "NTFY_TOKEN", "NTFY_REQUIRE_AUTH", "TELEGRAM_BOT_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    folder = write_open(tmp_path / "open")
    da.write(folder, da.build(folder, MORNING, []))
    fake = FakeNtfy()
    monkeypatch.setattr(da.requests, "post", fake)
    return folder, fake, tmp_path / "state" / "sent.json"


def test_send_posts_one_message_per_city_plus_a_summary(sender):
    folder, fake, ledger = sender
    assert da.send(folder, dry_run=False, ledger=ledger) == 0
    assert fake.topics() == ALL_TOPICS
    assert all("Authorization" not in c["headers"] for c in fake.calls)  # no token set
    fake.calls.clear()
    assert da.send(folder, dry_run=True, ledger=ledger) == 0 and fake.calls == []


def test_every_message_carries_a_code_the_site_can_check(sender):
    folder, fake, ledger = sender
    da.send(folder, dry_run=False, ledger=ledger)
    feed = json.loads((folder / "alerts_daily.json").read_text(encoding="utf-8"))
    codes = {a["code"] for a in feed["alerts"]} | {feed["summary_code"]}
    assert codes == {"LHE-2612200830", "ISB-2612200830", "KHI-2612200830", "PK-2612200830"}
    for c in fake.calls:
        code = c["json"]["click"].rsplit("=", 1)[1]
        assert code in codes and code in c["json"]["message"]
        assert c["json"]["click"].startswith(da.SITE + "/notify?verify=")


def test_authorized_publishing_sends_the_token_as_a_bearer_header(sender, monkeypatch):
    folder, fake, ledger = sender
    monkeypatch.setenv("NTFY_TOKEN", TOKEN)
    monkeypatch.setenv("NTFY_URL", "https://ntfy.example.org/")
    assert da.send(folder, dry_run=False, ledger=ledger) == 0
    assert fake.topics() == ALL_TOPICS
    assert {c["url"] for c in fake.calls} == {"https://ntfy.example.org"}
    assert all(c["headers"] == {"Authorization": f"Bearer {TOKEN}"} for c in fake.calls)


def test_missing_credentials_send_nothing_when_auth_is_required(sender, monkeypatch, caplog):
    folder, fake, ledger = sender
    monkeypatch.setenv("NTFY_REQUIRE_AUTH", "1")
    assert da.send(folder, dry_run=False, ledger=ledger) == 1
    assert fake.calls == []
    assert "NTFY_TOKEN is empty" in caplog.text


@pytest.mark.parametrize("status", [401, 403])
def test_rejected_credentials_fail_the_run_and_never_leak(sender, monkeypatch, caplog, status):
    folder, fake, ledger = sender
    monkeypatch.setenv("NTFY_TOKEN", TOKEN)
    fake.status = status
    assert da.send(folder, dry_run=False, ledger=ledger) == 1  # even though nothing crashed
    assert f"HTTP {status}" in caplog.text and "Nothing was published" in caplog.text
    assert TOKEN not in caplog.text
    assert json.loads(ledger.read_text()) == []  # nothing counted as delivered


def test_plain_http_server_is_refused(sender, monkeypatch):
    folder, fake, ledger = sender
    monkeypatch.setenv("NTFY_URL", "http://ntfy.example.org")
    with pytest.raises(ValueError, match="https"):
        da.send(folder, dry_run=False, ledger=ledger)
    assert fake.calls == []


@pytest.mark.parametrize(
    "fake",
    [FakeNtfy(status=500), FakeNtfy(error=requests.ConnectionError(f"https://x?auth={TOKEN}"))],
)
def test_service_failures_are_logged_without_secrets(sender, monkeypatch, caplog, fake):
    folder, _, ledger = sender
    monkeypatch.setattr(da.requests, "post", fake)
    monkeypatch.setenv("NTFY_TOKEN", TOKEN)
    assert da.send(folder, dry_run=False, ledger=ledger) == 1  # every message failed
    assert "did not deliver" in caplog.text and TOKEN not in caplog.text


def test_partial_failure_keeps_the_run_green_and_a_retry_sends_no_duplicates(sender, monkeypatch):
    folder, fake, ledger = sender
    real = fake.__call__

    def flaky(url, json=None, headers=None, timeout=None):
        if json["topic"] == "airtrace-pk-karachi" and not flaky.healed:
            raise requests.Timeout("slow")
        return real(url, json=json, headers=headers, timeout=timeout)

    flaky.healed = False
    monkeypatch.setattr(da.requests, "post", flaky)
    assert da.send(folder, dry_run=False, ledger=ledger) == 0
    assert "airtrace-pk-karachi" not in fake.topics() and len(fake.calls) == 3
    flaky.healed = True
    fake.calls.clear()
    assert da.send(folder, dry_run=False, ledger=ledger) == 0  # the task is retried
    assert fake.topics() == ["airtrace-pk-karachi"]  # only the one that failed
    fake.calls.clear()
    assert da.send(folder, dry_run=False, ledger=ledger) == 0 and fake.calls == []


def test_telegram_errors_never_log_the_bot_token(sender, monkeypatch, caplog):
    folder, fake, ledger = sender
    bot = "123456:unit-test-bot-token"
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", bot)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")

    def boom(token, chat, text):
        raise requests.ConnectionError(f"https://api.telegram.org/bot{token}/sendMessage")

    import airtrace.streaming.alert_bot as bot_module

    monkeypatch.setattr(bot_module, "send_telegram", boom)
    da.send(folder, dry_run=False, ledger=ledger)
    assert "Telegram did not deliver" in caplog.text and bot not in caplog.text


def test_site_check_finds_real_codes_and_rejects_fakes(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
    from views import notify

    folder = write_open(tmp_path)
    feed = da.build(folder, MORNING, [])
    assert [a["city_code"] for a in notify.find_alert(feed, " lhe-2612200830 ")] == ["LHE"]
    assert len(notify.find_alert(feed, "PK-2612200830")) == 3  # the summary = all cities
    for fake in ("LHE-2612200831", "PK-1111111111", "", "<script>", "LHE-26122008300"):
        assert notify.find_alert(feed, fake) == []
    assert notify.find_alert(None, "LHE-2612200830") == []


def test_no_credentials_are_committed():
    """Scan every tracked file for things that look like real tokens or keys."""
    root = Path(__file__).resolve().parents[1]
    files = subprocess.run(
        ["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True
    ).stdout.split()
    patterns = re.compile(
        r"tk_[a-z0-9]{29}\b"  # ntfy access token
        r"|hf_[A-Za-z0-9]{30,}"  # Hugging Face
        r"|gh[pousr]_[A-Za-z0-9]{36}"  # GitHub
        r"|\b\d{8,10}:[A-Za-z0-9_-]{35}\b"  # Telegram bot
        r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
        r"|\"private_key_id\"\s*:"  # Google service-account JSON
    )
    hits = []
    for name in files:
        path = root / name
        if path.suffix in {".parquet", ".duckdb", ".png", ".jpg", ".ico"} or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        hits += [f"{name}: {m.group(0)[:12]}..." for m in patterns.finditer(text)]
    assert hits == []


def test_dashboard_topic_names_match_the_sender():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
    from views import notify

    for name in ("Lahore", "Dera Ismail Khan", "Rawalpindi"):
        assert f"{notify.PREFIX}-{notify.slug(name)}" == da.topic(name)
