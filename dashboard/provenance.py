"""P0-2: what kind of number each value is, and how fresh it is.

Pure functions (pandas only), shared by the pages and checked by tests/test_provenance.py.

Kinds (fct_city_daily.pm25_provenance):
    measured     sensor readings used as reported
    calibrated   sensor readings corrected for their brand's known error (low-cost sensors,
                 not official monitors)
    mixed        part sensors, part computer estimate (sensors in under 75 % of the hours)
    estimated    the CAMS computer model only: no sensor reading
    unavailable  no value at all

Freshness is measured from the newest real observation, not from when the page is opened:
    fresh        <= 16 h: within one update cycle (twice a day + up to 4 h of sensor delay)
    delayed      <= 28 h: one update was missed
    stale        <= 7 days
    unavailable  older, missing, or an impossible (future) timestamp
"""

from __future__ import annotations

import math

import pandas as pd

KINDS = ["measured", "calibrated", "mixed", "estimated", "unavailable"]
SENSOR_KINDS = {"measured", "calibrated"}
SYMBOL = {"measured": "●", "calibrated": "●", "mixed": "◐", "estimated": "○", "unavailable": "–"}

FRESH_H = 16
DELAYED_H = 28
UNAVAILABLE_H = 7 * 24
FUTURE_TOLERANCE_H = 1  # clocks differ a little; more than this ahead is an invalid timestamp

# Older exports have no pm25_provenance: derive the coarse kind from pm25_best_source.
_FROM_SOURCE = {
    "reference": "measured",
    "sensors": "measured",
    "sensors_limited": "measured",
    "mixed": "mixed",
    "cams_city": "estimated",
    "cams_national": "estimated",
    "cams": "estimated",
}


def from_source(source) -> str:
    if not isinstance(source, str):
        return "unavailable"
    return _FROM_SOURCE.get(source, "unavailable")


SENSOR_CHECKS = ["corroborated", "sensors_disagree", "uncorroborated", "no_sensor"]


def ranking_kind(kind, check) -> str:
    """Short kind for the ranking: sensor / disagree / mixed / estimated / unavailable.
    A sensor day whose 2 sensors disagree (P0-2b) is shown as such, never as plain "sensor"."""
    if kind in SENSOR_KINDS:
        return "disagree" if check == "sensors_disagree" else "sensor"
    return kind if kind in KINDS else "unavailable"


def ensure_provenance(daily: pd.DataFrame) -> pd.DataFrame:
    """city_daily with a pm25_provenance column, also for data published before P0-2."""
    out = daily.copy()
    if "pm25_provenance" not in out.columns:
        src = out["pm25_best_source"] if "pm25_best_source" in out.columns else None
        out["pm25_provenance"] = src.map(from_source) if src is not None else "estimated"
    no_value = out["pm25_best_mean"].isna() if "pm25_best_mean" in out.columns else False
    out.loc[no_value, "pm25_provenance"] = "unavailable"
    out["pm25_provenance"] = out["pm25_provenance"].where(
        out["pm25_provenance"].isin(KINDS), "unavailable"
    )
    if "sensor_check" not in out.columns:  # data published before P0-2b: not known
        out["sensor_check"] = None
    return out


def is_sensor(kind) -> bool:
    return kind in SENSOR_KINDS


def _utc(value) -> pd.Timestamp | None:
    try:
        ts = pd.Timestamp(value)
    except (ValueError, TypeError):
        return None
    if ts is pd.NaT or pd.isna(ts):
        return None
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def age_hours(last_obs, now) -> float | None:
    ts, ref = _utc(last_obs), _utc(now)
    if ts is None or ref is None:
        return None
    return (ref - ts).total_seconds() / 3600


def freshness(last_obs, now) -> str:
    """fresh / delayed / stale / unavailable, from the observation's own timestamp."""
    age = age_hours(last_obs, now)
    if age is None or math.isnan(age) or age < -FUTURE_TOLERANCE_H:
        return "unavailable"
    if age <= FRESH_H:
        return "fresh"
    if age <= DELAYED_H:
        return "delayed"
    if age <= UNAVAILABLE_H:
        return "stale"
    return "unavailable"


def map_style(kind: str, rgb: list[int]) -> tuple[list[int], list[int], int]:
    """(fill RGBA, outline RGB, outline px): sensor cities filled, mixed faded, estimates an
    empty ring in the level's colour, so an estimate never looks like a measurement."""
    if kind in SENSOR_KINDS:
        return [*rgb, 235], [255, 255, 255], 2
    if kind == "mixed":
        return [*rgb, 110], list(rgb), 2
    if kind == "estimated":
        return [*rgb, 0], list(rgb), 4
    return [160, 160, 160, 0], [160, 160, 160], 2


def ranking(today: pd.DataFrame, sensor_only: bool = False) -> pd.DataFrame:
    """Worst first; cities without a value last. sensor_only keeps measured/calibrated days."""
    rows = today[today["pm25_provenance"].isin(SENSOR_KINDS)] if sensor_only else today
    return rows.sort_values("pm25_best_mean", ascending=False, na_position="last").reset_index(
        drop=True
    )


def coverage(today: pd.DataFrame) -> dict[str, int]:
    kinds = today["pm25_provenance"]
    return {
        "sensor": int(kinds.isin(SENSOR_KINDS).sum()),
        "mixed": int((kinds == "mixed").sum()),
        "estimated": int((kinds == "estimated").sum()),
        "unavailable": int((kinds == "unavailable").sum()),
        "total": int(len(kinds)),
    }


def trend_points(d: pd.DataFrame, start, end) -> pd.DataFrame:
    """One row per calendar day from start to end. Days without data keep an empty value
    (the chart shows a gap) and kind "unavailable": nothing is filled in."""
    days = pd.DataFrame({"local_date": pd.date_range(pd.Timestamp(start), pd.Timestamp(end))})
    have = d[["local_date", "pm25_best_mean", "pm25_provenance"]].copy()
    have["local_date"] = pd.to_datetime(have["local_date"])
    out = days.merge(have, on="local_date", how="left")
    out["pm25_provenance"] = out["pm25_provenance"].fillna("unavailable")
    out.loc[out["pm25_best_mean"].isna(), "pm25_provenance"] = "unavailable"
    out["group"] = out["pm25_provenance"].map(lambda k: "sensor" if k in SENSOR_KINDS else k)
    return out


def period_kind(d: pd.DataFrame) -> str:
    """One city over a period: sensor (75 %+ of days with a value from sensors), mixed,
    estimated (no sensor day) or unavailable (no value)."""
    kinds = d.loc[d["pm25_best_mean"].notna(), "pm25_provenance"]
    if kinds.empty:
        return "unavailable"
    sensor = kinds.isin(SENSOR_KINDS).sum()
    if sensor * 4 >= len(kinds) * 3:
        return "sensor"
    if sensor == 0 and not (kinds == "mixed").any():
        return "estimated"
    return "mixed"
