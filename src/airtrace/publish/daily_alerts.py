"""Daily smog alerts in Urdu and English (Fix 6).

    python -m airtrace.publish.daily_alerts build   # after export_open_data, before publishing
    python -m airtrace.publish.daily_alerts send    # after publishing  [--dry-run]

`build` reads the files about to be published (data/open) and decides, for every city,
how bad the air will be TODAY and TOMORROW (Pakistan time):

* our forecast (the average of LightGBM and the LSTM) where the city has one, else
* the computer estimate (CAMS) corrected with the city's own recent numbers, the same
  correction the "Our number" values use (CAMS alone reads far too low in smog).

A city gets an alert when a day is "Unhealthy" or worse (PM2.5 >= 55.5). Each city and day
is announced once; a second message only if the level gets worse. The history (30 days)
is published with the open dataset as alerts_daily.json and alerts.xml (an RSS feed),
which is also how the next run knows what was already sent.

`send` posts the new alerts as phone notifications through ntfy (https://ntfy.sh, free,
no account): one topic per city, e.g. airtrace-pk-lahore, plus airtrace-pk for a
nationwide summary. If TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set, the summary also
goes to Telegram.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import UTC, date, datetime, timedelta
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
import requests

from airtrace.common.config import get_settings
from airtrace.common.logging import get_logger

log = get_logger("daily_alerts")

PKT = timedelta(hours=5)  # Pakistan has no daylight saving
SITE = "https://airtrace-pakistan.streamlit.app"
DEFAULT_OPEN_REPO = "ZoyaJabeen/airtrace-open"
NTFY = "https://ntfy.sh"
HISTORY_DAYS = 30
EVENING_HOUR = 18  # from 6 pm Pakistan time, "today" is over: only tomorrow is announced
RATIO_DAYS = 7
RATIO_LIMITS = (0.5, 3.0)  # same clamp as the CAMS adjustment in dbt

# EPA PM2.5 levels (lower bound, English, Urdu); alerts start at index 3
LEVELS = [
    (0.0, "Good", "اچھی"),
    (9.1, "Moderate", "معتدل"),
    (35.5, "Unhealthy for sensitive groups", "حساس افراد کے لیے غیر صحت بخش"),
    (55.5, "Unhealthy", "غیر صحت بخش"),
    (125.5, "Very unhealthy", "انتہائی غیر صحت بخش"),
    (225.5, "Hazardous", "خطرناک"),
]
ALERT_FROM = 3

# short advice per alert level (same meaning as the website's advice)
ADVICE = {
    3: (
        "Limit time outdoors, wear an N95 mask outside, keep windows closed.",
        "باہر کم وقت گزاریں، باہر N95 ماسک پہنیں، کھڑکیاں بند رکھیں۔",
    ),
    4: (
        "Children, older people and people with asthma or heart disease should stay indoors. "
        "No outdoor exercise.",
        "بچے، بزرگ اور دمہ یا دل کے مریض گھر کے اندر رہیں۔ باہر ورزش نہ کریں۔",
    ),
    5: (
        "Everyone should stay indoors. Seek medical help for breathing difficulty.",
        "سب لوگ گھر کے اندر رہیں۔ سانس میں دشواری ہو تو فوراً ڈاکٹر سے رجوع کریں۔",
    ),
}
DAY_WORDS = {0: ("today", "آج"), 1: ("tomorrow", "کل")}


def level_of(pm25: float) -> int:
    return max(i for i, (lower, _, _) in enumerate(LEVELS) if pm25 >= lower)


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def topic(city_name: str | None = None) -> str:
    prefix = os.environ.get("AIRTRACE_NTFY_PREFIX", "").strip() or "airtrace-pk"
    return f"{prefix}-{slug(city_name)}" if city_name else prefix


# ---------- what will the air be like? ---------------------------------------------------


def cams_ratio(daily: pd.DataFrame) -> pd.Series:
    """Per city: our number / raw CAMS over the last complete days (ratio of sums)."""
    full = daily[daily["hours_with_pm25"] >= 20].dropna(subset=["pm25_best_mean", "pm25_mean"])
    recent = full[full["local_date"] > full["local_date"].max() - pd.Timedelta(days=RATIO_DAYS)]
    g = recent.groupby("city_code")[["pm25_best_mean", "pm25_mean"]].sum()
    return (g["pm25_best_mean"] / g["pm25_mean"]).clip(*RATIO_LIMITS)


def expected(daily: pd.DataFrame, forecasts: pd.DataFrame, days: list[date]) -> pd.DataFrame:
    """One row per city and day: expected daily mean PM2.5 and where it comes from."""
    f = forecasts.copy()
    f["target_date"] = pd.to_datetime(f["target_date"]).dt.date
    f = f[f["target_date"].isin(days)]
    ours = f[f["model"] == "combined"]
    if ours.empty:  # data from before Fix 7
        ours = f[f["model"] == "lightgbm"]
    ours = ours[["city_code", "target_date", "predicted_pm25"]].assign(source="forecast")
    cams = f[f["model"] == "cams"][["city_code", "target_date", "predicted_pm25"]]
    ratio = cams_ratio(daily)
    cams = cams.assign(
        predicted_pm25=cams["predicted_pm25"] * cams["city_code"].map(ratio).fillna(1.0),
        source="corrected_cams",
    )
    have = set(zip(ours["city_code"], ours["target_date"], strict=True))
    cams = cams[
        [(c, d) not in have for c, d in zip(cams["city_code"], cams["target_date"], strict=True)]
    ]
    out = pd.concat([ours, cams], ignore_index=True).dropna(subset=["predicted_pm25"])
    return out.rename(columns={"predicted_pm25": "pm25", "target_date": "day"})


# ---------- messages -------------------------------------------------------------------


def city_message(name: str, name_ur: str, rows: list[dict], today: date) -> tuple[str, str, str]:
    """Title (English), message in English, message in Urdu for one city."""
    rows = sorted(rows, key=lambda r: r["day"])
    worst = max(rows, key=lambda r: r["level"])
    en_parts, ur_parts = [], []
    for r in rows:
        ahead = (r["day"] - today).days
        en_day, ur_day = DAY_WORDS.get(ahead, (r["day"].strftime("%d %b"), r["day"].isoformat()))
        _, lvl_en, lvl_ur = LEVELS[r["level"]]
        en_parts.append(f"{en_day}: {lvl_en} ({r['pm25']:.0f})")
        ur_parts.append(f"{ur_day}: {lvl_ur} ({r['pm25']:.0f})")
    adv_en, adv_ur = ADVICE[min(worst["level"], 5)]
    title = f"{name}: {LEVELS[worst['level']][1]} air"
    en = f"{name}, {'; '.join(en_parts)}. {adv_en}"
    ur = f"{name_ur}، {'؛ '.join(ur_parts)}۔ {adv_ur}"
    if any(r["source"] == "corrected_cams" for r in rows):  # no forecast of our own here
        en += " (Computer estimate: this city has few or no air sensors.)"
        ur += " (کمپیوٹر کا اندازہ: اس شہر میں سینسر کم یا نہیں ہیں۔)"
    return title, en, ur


# ---------- build ----------------------------------------------------------------------


def previous_alerts(open_dir: Path) -> list[dict]:
    """The history published last time (the public file), or [] if there is none."""
    repo = os.environ.get("HF_OPEN_REPO", "").strip() or DEFAULT_OPEN_REPO
    try:
        r = requests.get(
            f"https://huggingface.co/datasets/{repo}/resolve/main/alerts_daily.json", timeout=60
        )
        if r.status_code == 404:
            return []
        r.raise_for_status()
        return r.json().get("alerts", [])
    except (requests.RequestException, ValueError) as exc:
        log.warning("Could not read the previous alerts (%s): starting a new history", exc)
        return []


def build(open_dir: Path, now: datetime, history: list[dict]) -> dict:
    daily = pd.read_parquet(open_dir / "city_daily.parquet")
    daily["local_date"] = pd.to_datetime(daily["local_date"])
    cities = pd.read_parquet(open_dir / "cities.parquet").set_index("city_code")
    fpath = open_dir / "forecasts_latest.parquet"
    forecasts = pd.read_parquet(fpath) if fpath.exists() else pd.DataFrame(
        columns=["model", "city_code", "target_date", "predicted_pm25"]
    )  # fmt: skip

    local = now + PKT
    today = local.date()
    days = (
        [today, today + timedelta(days=1)]
        if local.hour < EVENING_HOUR
        else [today + timedelta(days=1)]
    )
    exp = expected(daily, forecasts, days)
    exp["level"] = exp["pm25"].map(level_of)

    run = now.isoformat(timespec="seconds")
    sent = {}  # (city, day) -> highest level announced so far
    for a in history:
        for d in a["days"]:
            key = (a["city_code"], d["day"])
            sent[key] = max(sent.get(key, -1), d["level"])

    new = []
    for code, g in exp[exp["level"] >= ALERT_FROM].groupby("city_code"):
        rows = [
            {"day": r.day, "pm25": float(r.pm25), "level": int(r.level), "source": r.source}
            for r in g.itertuples()
            if int(r.level) > sent.get((code, r.day.isoformat()), -1)
        ]
        if not rows:
            continue
        name, name_ur = cities.loc[code, "city_name"], cities.loc[code, "city_name_ur"]
        title, en, ur = city_message(name, name_ur, rows, today)
        new.append(
            {
                "id": f"{code}-{run}",
                "issued_at_utc": run,
                "city_code": code,
                "city": name,
                "city_ur": name_ur,
                "level": max(r["level"] for r in rows),
                "days": [{**r, "day": r["day"].isoformat()} for r in rows],
                "title": title,
                "message_en": en,
                "message_ur": ur,
                "topic": topic(name),
            }
        )
    cutoff = (now - timedelta(days=HISTORY_DAYS)).isoformat(timespec="seconds")
    kept = [a for a in history if a["issued_at_utc"] >= cutoff]
    feed = {
        "generated_at_utc": run,
        "rule": "A city is announced when a day is Unhealthy or worse (PM2.5 >= 55.5), "
        "once per city and day, again only if it gets worse.",
        "new_in_this_run": [a["id"] for a in new],
        "outlook": [
            {
                "city_code": r.city_code,
                "day": r.day.isoformat(),
                "pm25": round(float(r.pm25), 1),
                "level": int(r.level),
                "source": r.source,
            }
            for r in exp.sort_values(["day", "pm25"], ascending=[True, False]).itertuples()
        ],  # fmt: skip
        "alerts": new + kept,
    }
    return feed


def rss(feed: dict) -> str:
    items = []
    for a in feed["alerts"][:50]:
        when = format_datetime(datetime.fromisoformat(a["issued_at_utc"]).astimezone(UTC))
        items.append(
            "<item>"
            f"<title>{escape(a['title'])}</title>"
            f"<description>{escape(a['message_en'] + ' | ' + a['message_ur'])}</description>"
            f"<link>{SITE}/city</link>"
            f'<guid isPermaLink="false">{escape(a["id"])}</guid>'
            f"<pubDate>{when}</pubDate>"
            "</item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        "<title>AirTrace: smog alerts for Pakistan</title>"
        f"<link>{SITE}</link>"
        "<description>Cities where the air is expected to be Unhealthy or worse today or "
        "tomorrow, in English and Urdu. A student project, not an official warning."
        "</description>" + "".join(items) + "</channel></rss>\n"
    )


def write(open_dir: Path, feed: dict) -> None:
    (open_dir / "alerts_daily.json").write_text(
        json.dumps(feed, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (open_dir / "alerts.xml").write_text(rss(feed), encoding="utf-8")


# ---------- send -----------------------------------------------------------------------


def summary(new: list[dict]) -> tuple[str, str]:
    worst = sorted(new, key=lambda a: -max(d["pm25"] for d in a["days"]))
    names = ", ".join(f"{a['city']} ({max(d['pm25'] for d in a['days']):.0f})" for a in worst)
    names_ur = "، ".join(a["city_ur"] for a in worst)
    return (
        f"Unhealthy air expected in {len(new)} cities: {names}.",
        f"{len(new)} شہروں میں غیر صحت بخش ہوا متوقع: {names_ur}۔",
    )


def post_ntfy(topic_name: str, title: str, body: str, level: int) -> None:
    r = requests.post(
        NTFY,
        json={
            "topic": topic_name,
            "title": title,
            "message": body,
            "tags": ["warning"] if level >= 4 else ["mask"],
            "priority": 4 if level >= 4 else 3,
            "click": f"{SITE}/city",
        },
        timeout=20,
    )
    r.raise_for_status()


def send(open_dir: Path, dry_run: bool) -> int:
    feed = json.loads((open_dir / "alerts_daily.json").read_text(encoding="utf-8"))
    new_ids = set(feed["new_in_this_run"])
    new = [a for a in feed["alerts"] if a["id"] in new_ids]
    if not new:
        log.info("No new alerts in this run")
        return 0
    messages = [
        (a["topic"], a["title"], f"{a['message_en']}\n\n{a['message_ur']}", a["level"]) for a in new
    ]
    en, ur = summary(new)
    top = max(a["level"] for a in new)
    messages.append((topic(), "AirTrace: smog alert", f"{en}\n\n{ur}\n\n{SITE}", top))
    failed = 0
    for t, title, body, level in messages:
        if dry_run:
            log.info("DRY-RUN %s | %s\n%s", t, title, body)
            continue
        try:
            post_ntfy(t, title, body, level)
            log.info("Sent to ntfy topic %s", t)
        except requests.RequestException as exc:
            failed += 1
            log.error("ntfy refused %s: %s", t, exc)
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if token and chat and not dry_run:
        from airtrace.streaming.alert_bot import send_telegram

        try:
            send_telegram(token, chat, f"{en}\n\n{ur}\n\n{SITE}")
        except (requests.RequestException, RuntimeError) as exc:
            failed += 1
            log.error("Telegram: %s", exc)
    return 1 if failed == len(messages) else 0  # partial delivery is not a failed run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["build", "send"])
    parser.add_argument("--dry-run", action="store_true", help="log messages, send nothing")
    args = parser.parse_args(argv)
    open_dir = get_settings().data_dir / "open"
    if args.action == "build":
        now = datetime.now(UTC).replace(microsecond=0)
        feed = build(open_dir, now, previous_alerts(open_dir))
        write(open_dir, feed)
        log.info(
            "%d new alert(s); %d in the 30-day history",
            len(feed["new_in_this_run"]),
            len(feed["alerts"]),
        )
        return 0
    return send(open_dir, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
