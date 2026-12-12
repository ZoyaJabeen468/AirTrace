"""OpenAQ collector: ground station measurements (Chapter 1, Module 5 ground truth).

Two raw outputs:
1. `locations`: every OpenAQ location in Pakistan, with its sensors (a snapshot
   of the station "dimension").
2. `sensor_hours`: hourly PM2.5 averages for the last few days, one API call
   per *active* PM2.5 sensor.

OpenAQ allows 60 requests per minute, so we pace ourselves at about 50 per minute.
That's **rate limiting**: being a polite API client so the key isn't blocked.
"""

from __future__ import annotations

import time
from datetime import timedelta

import requests

from airtrace.common.logging import get_logger
from airtrace.ingestion.base import Context, RawFile, envelope
from airtrace.ingestion.http import DEFAULT_TIMEOUT, make_session

BASE = "https://api.openaq.org/v3"
# Per-sensor calls: give up fast. A slow sensor is skipped and picked up by the
# next run's overlapping window. Waiting minutes for one sensor delays all the others.
SENSOR_TIMEOUT = (5, 8)  # (connect, read) seconds
PM25 = "pm25"
log = get_logger("openaq")


def _get(ctx: Context, path: str, params: dict, session=None, timeout=DEFAULT_TIMEOUT) -> dict:
    key = ctx.settings.require("openaq_api_key")
    response = (session or ctx.session).get(
        f"{BASE}{path}", params=params, headers={"X-API-Key": key}, timeout=timeout
    )
    response.raise_for_status()
    remaining = response.headers.get("x-ratelimit-remaining")
    reset = response.headers.get("x-ratelimit-reset")
    if remaining is not None and remaining.isdigit() and int(remaining) <= 1 and reset:
        time.sleep(min(float(reset), 60) + 1)  # wait for the rate-limit window to reset
    return response.json()


def _fetch_locations(ctx: Context) -> list[dict]:
    results, page, limit = [], 1, 1000
    while True:
        body = _get(ctx, "/locations", {"iso": "PK", "limit": limit, "page": page})
        batch = body.get("results", [])
        results.extend(batch)
        if len(batch) < limit:
            return results
        page += 1


def field(obj: dict, *names: str):
    """First of `names` present in `obj`.

    OpenAQ renamed its location fields from camelCase to snake_case on 12 Dec 2026
    (`datetimeLast` -> `datetime_last`, `isMonitor` -> `is_monitor`). Reading both keeps
    the collector working with either version (schema drift).
    """
    for name in names:
        if obj.get(name) is not None:
            return obj[name]
    return None


def active_pm25_sensors(locations: list[dict], now, active_days: int = 3) -> list[dict]:
    """PM2.5 sensors at locations that reported within the last `active_days`."""
    cutoff = (now - timedelta(days=active_days)).isoformat()
    sensors = []
    for loc in locations:
        last = (field(loc, "datetime_last", "datetimeLast") or {}).get("utc")
        if not last or last < cutoff:
            continue
        for sensor in loc.get("sensors", []):
            if sensor.get("parameter", {}).get("name") == PM25:
                sensors.append({"sensor_id": sensor["id"], "location_id": loc["id"]})
    return sensors


def collect_openaq(
    ctx: Context,
    lookback_hours: int = 72,
    pause_s: float = 1.2,
    max_sensors: int | None = None,
    time_budget_s: float = 600,
    retry_wait_s: float = 60,
) -> list[RawFile]:
    locations = _fetch_locations(ctx)
    files = [
        RawFile(
            name="locations",
            ext="json",
            data=envelope("openaq_locations", ctx, {"path": "/locations", "iso": "PK"}, locations),
            records=len(locations),
        )
    ]

    sensors = active_pm25_sensors(locations, ctx.now)
    if locations and not sensors:
        # Hundreds of locations but no active sensor means we misread the response
        # (this is how an API rename once made a run "succeed" with zero data).
        raise RuntimeError(
            f"{len(locations)} OpenAQ locations but 0 active PM2.5 sensors: "
            "did the API response format change?"
        )
    if max_sensors is not None:
        sensors = sensors[:max_sensors]
    window = {
        "datetime_from": (ctx.now - timedelta(hours=lookback_hours)).isoformat(),
        "datetime_to": ctx.now.isoformat(),
        "limit": 1000,
    }
    log.info(
        "Fetching hourly PM2.5 for %d active sensors (about %.0f s)",
        len(sensors),
        len(sensors) * pause_s,
    )

    # One quick retry at most for sensor calls (the shared session retries 4 times)
    quick = (
        make_session(total_retries=1, backoff=1)
        if isinstance(ctx.session, requests.Session)
        else None
    )

    deadline = time.monotonic() + time_budget_s

    def fetch(sensor: dict) -> dict:
        try:
            body = _get(ctx, f"/sensors/{sensor['sensor_id']}/hours", window, quick, SENSOR_TIMEOUT)
            return {**sensor, "status": "ok", "body": body}
        except Exception as exc:  # one broken sensor must not stop the rest
            code = getattr(getattr(exc, "response", None), "status_code", None)
            return {
                **sensor,
                "status": "error",
                "error": f"{type(exc).__name__} {code or ''}".strip(),
            }

    results: dict[int, dict] = {}
    skipped = 0
    for i, sensor in enumerate(sensors):
        if time.monotonic() > deadline:
            # Save what we have rather than hang; the next run's overlapping
            # 3-day window will fill the gap.
            skipped = len(sensors) - i
            log.warning("Time budget reached: skipping the last %d sensors", skipped)
            break
        if i and i % 25 == 0:
            done_failed = sum(r["status"] != "ok" for r in results.values())
            log.info("  ... %d/%d sensors done (%d failed)", i, len(sensors), done_failed)
        results[sensor["sensor_id"]] = fetch(sensor)
        if i < len(sensors) - 1:
            time.sleep(pause_s)

    # Second pass: errors are often temporary (rate limit, busy server). Wait for
    # the rate-limit window to reset, then retry each failed sensor once.
    retry = [s for s in sensors if results.get(s["sensor_id"], {}).get("status") == "error"]
    if retry and time.monotonic() + retry_wait_s < deadline:
        log.info("Retrying %d failed sensors after %.0f s", len(retry), retry_wait_s)
        time.sleep(retry_wait_s)
        for sensor in retry:
            if time.monotonic() > deadline:
                break
            results[sensor["sensor_id"]] = {**fetch(sensor), "retried": True}
            time.sleep(pause_s)

    responses = list(results.values())
    failed = sum(r["status"] != "ok" for r in responses)
    rows = sum(len(r["body"].get("results", [])) for r in responses if r["status"] == "ok")
    if failed:
        reasons = sorted({r["error"] for r in responses if r["status"] != "ok"})
        log.warning("%d sensors still failed (%s)", failed, ", ".join(reasons))

    if sensors and failed == len(sensors):
        raise RuntimeError(f"all {failed} OpenAQ sensor requests failed")

    files.append(
        RawFile(
            name="sensor_hours",
            ext="json",
            data=envelope(
                "openaq_sensor_hours", ctx, {"path": "/sensors/{id}/hours", **window}, responses
            ),
            records=rows,
            meta={"sensors": len(sensors), "sensors_failed": failed, "sensors_skipped": skipped},
        )
    )
    return files
