"""Daily smog alerts in Urdu and English (Fix 6).

    python -m airtrace.publish.daily_alerts build   # after export_open_data, before publishing
    python -m airtrace.publish.daily_alerts send    # after publishing  [--dry-run]

`build` reads the files about to be published (data/open) and decides, for every city,
how bad the air will be TODAY and TOMORROW (Pakistan time):

* our forecast (the average of LightGBM and the LSTM) where the city has one, else
* the computer estimate (CAMS) corrected with the city's own recent numbers, the same
  correction the "Our number" values use (CAMS alone reads far too low in smog).

  P0-2b safeguard: that correction ("multiplier") is our number / CAMS over the last 7 days,
  and a day only counts with its own value when it can be trusted: sensor-corroborated
  (an official monitor, 3+ sensors or 2 agreeing sensors in 75 %+ of its hours) or a pure
  estimate.
  A day resting on ONE sensor, on 2 sensors that disagree, or on a few sensor hours counts
  as the model estimate of that day instead (CAMS x the 3+-sensor ratio, which is what the
  site showed before P0-2). With fewer than 3 usable days the national ratio is used.
  So one unverified sensor can never set a city's alerts.

P0.3 transparency: where an outlook row or alert uses our forecast, it carries the input
provenance recorded when THAT forecast was issued (forecast/predict.py): status, newest
qualifying sensor truth and its age, issue time, and a plain note when the inputs were
stale, unavailable, partial or not recorded. This only describes the inputs: values,
levels, the choice of source and the repeat rules are exactly as before.

A city gets an alert when a day is "Unhealthy" or worse (PM2.5 >= 55.5). Each city and day
is announced once; a second message only if the level gets worse. The history (30 days)
is published with the open dataset as alerts_daily.json and alerts.xml (an RSS feed),
which is also how the next run knows what was already sent.

`send` posts the new alerts as phone notifications through ntfy (https://ntfy.sh, free,
no account): one topic per city, e.g. airtrace-pk-lahore, plus airtrace-pk for a
nationwide summary. If TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set, the summary also
goes to Telegram.

Security (P0-1, docs/SECURITY.md). On ntfy.sh's free tier a topic cannot be reserved, so
ANYONE can post to these topics; the code cannot change that. What it does instead:

* The official record is alerts_daily.json in the open dataset, which only the pipeline's
  Hugging Face token can write. Every alert has a short code (e.g. LHE-2612200815) and
  every message ends with that code and a link to the site's check page, which looks the
  code up in the official record. A fake message has no code the site knows.
* Authenticated publishing is built in: NTFY_TOKEN (sent as a Bearer header) for reserved
  topics or a self-hosted server (NTFY_URL, https only). NTFY_REQUIRE_AUTH=1 refuses to
  send without a token. A rejected token (HTTP 401/403) publishes nothing and fails the run.
* Credentials never appear in logs: errors are logged as topic + HTTP status only.
* A local ledger (data/state/alerts_sent.json) makes a retried run skip messages it
  already delivered.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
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
SUMMARY_CODE = "PK"  # the nationwide summary's code prefix (city codes have 3 letters)
HISTORY_DAYS = 30
EVENING_HOUR = 18  # from 6 pm Pakistan time, "today" is over: only tomorrow is announced
RATIO_DAYS = 7
RATIO_LIMITS = (0.5, 3.0)  # same clamp as the CAMS adjustment in dbt
MIN_RATIO_DAYS = 3  # fewer usable days than this: use the national ratio instead
TRUSTED_CHECKS = {"corroborated", "no_sensor"}  # fct_city_daily.sensor_check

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

# P0.3: input provenance of our forecast, copied from forecasts_latest into the feed
FORECAST_PROVENANCE = {
    "input_day_status": "forecast_input_day_status",
    "truth_latest_date": "forecast_truth_latest_date",
    "truth_age_days": "forecast_truth_age_days",
    "issued_at_utc": "forecast_issued_at_utc",
}
TRUTH_MAX_AGE_DAYS = 2  # same rule as the website's forecast display (forecast_rules.py)


def level_of(pm25: float) -> int:
    return max(i for i, (lower, _, _) in enumerate(LEVELS) if pm25 >= lower)


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def alert_code(prefix: str, now: datetime) -> str:
    """Short code people can check on the site: city (or PK) + Pakistan time of the run."""
    return f"{prefix}-{now + PKT:%y%m%d%H%M}"


def verify_url(code: str) -> str:
    return f"{SITE}/notify?verify={code}"


def footer(code: str) -> str:
    return (
        f"AirTrace code {code}. Check it is genuine: {verify_url(code)}\n"
        f"اصلی ہونے کی تصدیق کریں، کوڈ {code}"
    )


def topic(city_name: str | None = None) -> str:
    prefix = os.environ.get("AIRTRACE_NTFY_PREFIX", "").strip() or "airtrace-pk"
    return f"{prefix}-{slug(city_name)}" if city_name else prefix


# ---------- what will the air be like? ---------------------------------------------------


def alert_grade(daily: pd.DataFrame) -> pd.Series:
    """Each day's value as the multiplier may use it (P0-2b safeguard, see the docstring).

    Trusted days (sensor-corroborated, or no sensor at all, i.e. already an estimate) keep
    our number. Other sensor days (one sensor, 2 sensors that disagree, a few sensor hours)
    count as the model estimate: CAMS x the city's 3+-sensor ratio, else the national one.
    Data published before P0-2b has no sensor_check: every day is used as it is.
    """
    value = daily["pm25_best_mean"]
    if "sensor_check" not in daily.columns:
        return value
    ratio = daily["cams_city_ratio"].fillna(daily["cams_national_ratio"])
    estimate = daily["pm25_mean"] * ratio
    trusted = daily["sensor_check"].isin(TRUSTED_CHECKS)
    return value.where(trusted, estimate)


def cams_ratio(daily: pd.DataFrame) -> pd.DataFrame:
    """Per city: the multiplier for raw CAMS, our number / CAMS over the last complete days
    (ratio of sums), from trusted days only (alert_grade), clamped to RATIO_LIMITS.

    Columns: ratio, basis ("recent_days" or "national" when the city has fewer than
    MIN_RATIO_DAYS usable days), days_used, sensor_days (days whose sensor value was used).
    """
    d = daily.assign(value=alert_grade(daily))
    full = d[d["hours_with_pm25"] >= 20].dropna(subset=["value", "pm25_mean"])
    end = full["local_date"].max()
    recent = full[full["local_date"] > end - pd.Timedelta(days=RATIO_DAYS)]
    sensor = (
        recent["sensor_check"].eq("corroborated")
        if "sensor_check" in recent.columns
        else pd.Series(False, index=recent.index)
    )
    g = (
        recent.assign(sensor=sensor)
        .groupby("city_code")
        .agg(
            value=("value", "sum"),
            cams=("pm25_mean", "sum"),
            days_used=("value", "size"),
            sensor_days=("sensor", "sum"),
        )
    )
    out = pd.DataFrame(
        {
            "ratio": (g["value"] / g["cams"]).clip(*RATIO_LIMITS),
            "basis": "recent_days",
            "days_used": g["days_used"].astype(int),
            "sensor_days": g["sensor_days"].astype(int),
        }
    )
    national = national_ratio(daily)
    thin = out["days_used"] < MIN_RATIO_DAYS
    if national is not None:
        out.loc[thin, "ratio"] = national
        out.loc[thin, "basis"] = "national"
        missing = sorted(set(daily["city_code"]) - set(out.index))
        extra = pd.DataFrame(
            {"ratio": national, "basis": "national", "days_used": 0, "sensor_days": 0},
            index=pd.Index(missing, name="city_code"),
        )
        out = pd.concat([out, extra])
    return out


def national_ratio(daily: pd.DataFrame) -> float | None:
    """The newest national ground/CAMS ratio (3+-sensor truth), if the data has it."""
    if "cams_national_ratio" not in daily.columns:
        return None
    r = daily.dropna(subset=["cams_national_ratio"])
    if r.empty:
        return None
    newest = r[r["local_date"] == r["local_date"].max()]
    return float(newest["cams_national_ratio"].median().clip(*RATIO_LIMITS))


def expected(daily: pd.DataFrame, forecasts: pd.DataFrame, days: list[date]) -> pd.DataFrame:
    """One row per city and day: expected daily mean PM2.5 and where it comes from."""
    f = forecasts.copy()
    f["target_date"] = pd.to_datetime(f["target_date"]).dt.date
    f = f[f["target_date"].isin(days)]
    ours = f[f["model"] == "combined"]
    if ours.empty:  # data from before Fix 7
        ours = f[f["model"] == "lightgbm"]
    # P0.3: the forecast's own input provenance travels with it (describes, changes nothing)
    prov = [c for c in FORECAST_PROVENANCE if c in ours.columns]
    ours = (
        ours[["city_code", "target_date", "predicted_pm25", *prov]]
        .rename(columns=FORECAST_PROVENANCE)
        .assign(source="forecast")
    )
    cams = f[f["model"] == "cams"][["city_code", "target_date", "predicted_pm25"]]
    ratio = cams_ratio(daily)
    mult = cams["city_code"].map(ratio["ratio"]).fillna(1.0)
    cams = cams.assign(
        predicted_pm25=cams["predicted_pm25"] * mult,
        source="corrected_cams",
        multiplier=mult,
        multiplier_basis=cams["city_code"].map(ratio["basis"]).fillna("none"),
        multiplier_sensor_days=cams["city_code"].map(ratio["sensor_days"]).fillna(0),
    )
    have = set(zip(ours["city_code"], ours["target_date"], strict=True))
    cams = cams[
        [(c, d) not in have for c, d in zip(cams["city_code"], cams["target_date"], strict=True)]
    ]
    out = pd.concat([ours, cams], ignore_index=True).dropna(subset=["predicted_pm25"])
    return out.rename(columns={"predicted_pm25": "pm25", "target_date": "day"})


# ---------- P0.3: what the forecast behind an alert could see ----------------------------


def _given(v) -> bool:
    return not (v is None or (not isinstance(v, str) and pd.isna(v)))


def input_state(status, age) -> str:
    """complete, partial, dated (truth exactly 2 days old), stale (older), unavailable,
    not_recorded (forecast issued before P0.3) or unknown. Mirrors the website's
    dashboard/forecast_rules.display_state, so pages and messages say the same."""
    status = str(status) if _given(status) else None
    age = int(age) if _given(age) else None
    if status == "unavailable":
        return "unavailable"
    if age is not None and age > TRUTH_MAX_AGE_DAYS:
        return "stale"
    if status in (None, "not_recorded"):
        return "not_recorded"
    if status == "stale":
        return "stale" if age is None else "dated"
    return status if status in ("partial", "complete") else "unknown"


def input_note(state: str, truth: str | None, age: int | None, lang: str = "en") -> str | None:
    """One plain sentence on the forecast's inputs, None when nothing needs saying."""
    if state == "stale":
        if lang == "ur":
            when = f" (آخری: {truth}، {age} دن پرانا)" if truth else ""
            return (
                "نوٹ: یہ اندازہ ہماری ماڈل پیش گوئی پر مبنی ہے جو تازہ قابلِ اعتماد سینسر ڈیٹا "
                f"کے بغیر بنی{when}۔ یہ ماڈل کا اندازہ ہے، پیمائش نہیں۔"
            )
        when = f" (newest: {truth}, {age} days old)" if truth else ""
        return (
            "Note: this outlook uses our model forecast, made without recent qualifying sensor "
            f"data{when}. It is a model estimate, not a measurement."
        )
    if state == "dated":
        if lang == "ur":
            return (
                "نوٹ: یہ اندازہ ہماری ماڈل پیش گوئی پر مبنی ہے جو "
                f"{age} دن پرانے سینسر ڈیٹا سے بنی (آخری: {truth})۔"
            )
        return (
            "Note: this outlook uses our model forecast, made from sensor data "
            f"{age} days old (newest: {truth})."
        )
    if state == "partial":
        if lang == "ur":
            return (
                "نوٹ: یہ اندازہ ہماری ماڈل پیش گوئی پر مبنی ہے جو "
                "پورے دن کا ان پٹ ڈیٹا آنے سے پہلے بنی۔"
            )
        return (
            "Note: this outlook uses our model forecast, made before a complete day's input "
            "data was available."
        )
    if state == "unavailable":
        if lang == "ur":
            return (
                "نوٹ: یہ اندازہ ہماری ماڈل پیش گوئی پر مبنی ہے جو "
                "ضروری ان پٹ ڈیٹا دستیاب نہ ہونے کے وقت بنی۔"
            )
        return (
            "Note: this outlook uses our model forecast, made while its required input data "
            "was unavailable."
        )
    if state in ("not_recorded", "unknown"):
        if lang == "ur":
            return "نوٹ: اس اندازے کے پیچھے پیش گوئی کے ڈیٹا کی تازگی ریکارڈ نہیں کی گئی۔"
        return "Note: input-data freshness was not recorded for the forecast behind this outlook."
    return None


def forecast_inputs(row) -> dict:
    """Feed fields for a row that uses our forecast: the provenance recorded when that
    forecast was issued (never worked out again from today's data)."""
    status = row.get("forecast_input_day_status")
    truth = row.get("forecast_truth_latest_date")
    age = row.get("forecast_truth_age_days")
    issued = row.get("forecast_issued_at_utc")
    truth = pd.Timestamp(truth).date().isoformat() if _given(truth) else None
    age = int(age) if _given(age) else None
    state = input_state(status, age)
    return {
        "forecast_input_day_status": str(status) if _given(status) else "not_recorded",
        "forecast_truth_latest_date": truth,
        "forecast_truth_age_days": age,
        "forecast_issued_at_utc": (
            pd.Timestamp(issued).isoformat(timespec="seconds") if _given(issued) else None
        ),
        "forecast_input_note": input_note(state, truth, age),
    }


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
    # P0.3: say what the forecast behind the alert could see (one run = one forecast)
    ours = [r for r in rows if r["source"] == "forecast" and r.get("forecast_input_note")]
    if ours:
        r = ours[0]
        state = input_state(r["forecast_input_day_status"], r["forecast_truth_age_days"])
        truth, age = r["forecast_truth_latest_date"], r["forecast_truth_age_days"]
        en += " " + input_note(state, truth, age, "en")
        ur += " " + input_note(state, truth, age, "ur")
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
            {
                "day": r["day"],
                "pm25": float(r["pm25"]),
                "level": int(r["level"]),
                "source": r["source"],
                **(forecast_inputs(r) if r["source"] == "forecast" else {}),
            }
            for _, r in g.iterrows()
            if int(r["level"]) > sent.get((code, r["day"].isoformat()), -1)
        ]
        if not rows:
            continue
        name, name_ur = cities.loc[code, "city_name"], cities.loc[code, "city_name_ur"]
        title, en, ur = city_message(name, name_ur, rows, today)
        new.append(
            {
                "id": f"{code}-{run}",
                "code": alert_code(code, now),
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
        "summary_code": alert_code(SUMMARY_CODE, now),
        "outlook": [
            {
                "city_code": r.city_code,
                "day": r.day.isoformat(),
                "pm25": round(float(r.pm25), 1),
                "level": int(r.level),
                "source": r.source,
                # P0-2b: for corrected CAMS, the multiplier and what it rests on
                **(
                    {
                        "multiplier": round(float(r.multiplier), 2),
                        "multiplier_basis": r.multiplier_basis,
                        "multiplier_sensor_days": int(r.multiplier_sensor_days),
                    }
                    if r.source == "corrected_cams"
                    else {}
                ),
                # P0.3: for our forecast, the inputs it was made from
                **(forecast_inputs(r._asdict()) if r.source == "forecast" else {}),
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


@dataclass(frozen=True)
class NtfyConfig:
    url: str
    token: str | None = field(default=None, repr=False)  # never printed
    require_auth: bool = False


def ntfy_config() -> NtfyConfig:
    url = os.environ.get("NTFY_URL", "").strip().rstrip("/") or NTFY
    if not url.startswith("https://"):
        raise ValueError("NTFY_URL must start with https:// (the token must never travel in clear)")
    token = os.environ.get("NTFY_TOKEN", "").strip() or None
    require = os.environ.get("NTFY_REQUIRE_AUTH", "").strip().lower() in {"1", "true", "yes"}
    return NtfyConfig(url=url, token=token, require_auth=require)


class PublishError(Exception):
    """A message was not delivered. Carries no request details, so no secret can leak."""

    def __init__(self, target: str, kind: str, status: int | None = None):
        self.target, self.kind, self.status = target, kind, status
        where = f"HTTP {status}" if status else kind
        super().__init__(f"{target}: {where}")


def post_ntfy(
    cfg: NtfyConfig, topic_name: str, title: str, body: str, level: int, click: str
) -> None:
    headers = {"Authorization": f"Bearer {cfg.token}"} if cfg.token else {}
    try:
        r = requests.post(
            cfg.url,
            json={
                "topic": topic_name,
                "title": title,
                "message": body,
                "tags": ["warning"] if level >= 4 else ["mask"],
                "priority": 4 if level >= 4 else 3,
                "click": click,
            },
            headers=headers,
            timeout=20,
        )
    except requests.RequestException as exc:
        raise PublishError(topic_name, type(exc).__name__) from None
    if r.status_code in (401, 403):
        raise PublishError(topic_name, "auth", r.status_code)
    if not 200 <= r.status_code < 300:
        raise PublishError(topic_name, "service", r.status_code)


def ledger_path(open_dir: Path) -> Path:
    return open_dir.parent / "state" / "alerts_sent.json"


def load_ledger(path: Path) -> set[str]:
    try:
        return set(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return set()


def save_ledger(path: Path, done: set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(done)[-5000:]), encoding="utf-8")


def send(open_dir: Path, dry_run: bool, ledger: Path | None = None) -> int:
    feed = json.loads((open_dir / "alerts_daily.json").read_text(encoding="utf-8"))
    new_ids = set(feed["new_in_this_run"])
    new = [a for a in feed["alerts"] if a["id"] in new_ids]
    if not new:
        log.info("No new alerts in this run")
        return 0
    cfg = ntfy_config()
    if cfg.require_auth and not cfg.token and not dry_run:
        log.error("NTFY_REQUIRE_AUTH is set but NTFY_TOKEN is empty: nothing was sent")
        return 1
    log.info("Publishing to %s (%s)", cfg.url, "authenticated" if cfg.token else "anonymous")
    messages = [
        (a["code"], a["topic"], a["title"],
         f"{a['message_en']}\n\n{a['message_ur']}\n\n{footer(a['code'])}", a["level"])
        for a in new
    ]  # fmt: skip
    en, ur = summary(new)
    top = max(a["level"] for a in new)
    pk = feed["summary_code"]
    messages.append((pk, topic(), "AirTrace: smog alert", f"{en}\n\n{ur}\n\n{footer(pk)}", top))
    ledger = ledger or ledger_path(open_dir)
    done = load_ledger(ledger)
    failed = auth_failed = 0
    for code, t, title, body, level in messages:
        key = f"{code}|ntfy|{t}"
        if dry_run:
            log.info("DRY-RUN %s | %s\n%s", t, title, body)
            continue
        if key in done:
            log.info("Already sent %s to %s: skipped", code, t)
            continue
        try:
            post_ntfy(cfg, t, title, body, level, verify_url(code))
            done.add(key)
            log.info("Sent %s to ntfy topic %s", code, t)
        except PublishError as exc:
            failed += 1
            if exc.kind == "auth":
                auth_failed += 1
                log.error(
                    "ntfy rejected %s (HTTP %s): the token is wrong, or the topic is reserved "
                    "by another account. Nothing was published.", t, exc.status,
                )  # fmt: skip
            else:
                log.error("ntfy did not deliver %s (%s)", t, exc)
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    key = f"{pk}|telegram"
    if token and chat and not dry_run and key not in done:
        from airtrace.streaming.alert_bot import send_telegram

        try:
            send_telegram(token, chat, f"{en}\n\n{ur}\n\n{footer(pk)}")
            done.add(key)
        except (requests.RequestException, RuntimeError) as exc:
            failed += 1
            # the request URL contains the bot token: log only the kind of error
            log.error("Telegram did not deliver the summary (%s)", type(exc).__name__)
    if not dry_run:
        save_ledger(ledger, done)
    if auth_failed:
        return 1  # a rejected credential is a security event: fail the run so it is seen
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
