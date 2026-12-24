"""Load the open dataset for the dashboard: from the public Hugging Face repo when
AIRTRACE_DATA_URL is set (the deployed app), otherwise from data/open (a laptop).
Every table is cached for an hour, the pipeline refreshes twice a day anyway."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

import pandas as pd
import provenance
import requests
import streamlit as st

LOCAL = Path(__file__).resolve().parents[1] / "data" / "open"


def base_url() -> str | None:
    url = os.environ.get("AIRTRACE_DATA_URL")
    if not url:
        try:
            url = st.secrets.get("AIRTRACE_DATA_URL")
        except Exception:  # no secrets file on a laptop
            url = None
    return url.rstrip("/") if url else None


def _fetch(name: str) -> bytes:
    url = base_url()
    if url:
        r = requests.get(f"{url}/{name}", timeout=60)
        r.raise_for_status()
        return r.content
    return (LOCAL / name).read_bytes()


# Caching: metadata.json is re-read every 5 minutes. Tables are cached per data version
# (its refresh time), so a new publish shows up within 5 minutes, and an unchanged one is
# never downloaded twice. (The version argument must not start with "_": Streamlit leaves
# such arguments out of the cache key.)
def version() -> str:
    return metadata()["refreshed_at_utc"]


def table(name: str) -> pd.DataFrame:
    return _table(name, version())


@st.cache_data(ttl=6 * 3600, max_entries=40, show_spinner="Loading data…")
def _table(name: str, data_version: str) -> pd.DataFrame:
    df = pd.read_parquet(io.BytesIO(_fetch(f"{name}.parquet")))
    for col in ("local_date", "issue_date", "target_date", "month"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    if name == "city_daily" and "pm25_best_mean" not in df.columns:
        # data published before Fix 1: fall back to the raw model value
        df["pm25_best_mean"] = df["pm25_mean"]
        df["pm25_best_source"] = "cams"
    if name == "city_daily":
        df = provenance.ensure_provenance(df)  # P0-2 (older exports: derived from the source)
    return df


def city_status() -> pd.DataFrame | None:
    """P0-2: per-city sensor counts and coverage (None for data published before it)."""
    if not has("city_status"):
        return None
    df = table("city_status")
    for col in ("as_of_utc", "last_sensor_reading_utc", "last_value_utc", "last_sensor_value_utc"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], utc=True, errors="coerce")
    return df.set_index("city_code")


@st.cache_data(ttl=300)
def metadata() -> dict:
    return json.loads(_fetch("metadata.json"))


def readme() -> str:
    return _readme(version())


@st.cache_data(ttl=6 * 3600, max_entries=2)
def _readme(data_version: str) -> str:
    return _fetch("README.md").decode("utf-8")


def download_link(name: str) -> str | None:
    url = base_url()
    return f"{url}/{name}" if url else None


RECENT_HOURS = 40


def hour_by_month(days: int = 365) -> pd.DataFrame:
    return _hour_by_month(days, version())


def _hour_by_month(days: int, data_version: str) -> pd.DataFrame:
    return _hourly(days, data_version)[0]


def recent_hours() -> pd.DataFrame:
    """The newest hours of every city: city_code, local_date, local_hour, pm25 (empty where there
    is no value) and pm25_provenance. Nothing is filled in."""
    return _hourly(365, version())[1]


@st.cache_data(ttl=6 * 3600, max_entries=2, show_spinner="Loading hourly data…")
def _hourly(days: int, data_version: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """From the big hourly file, read once: (average PM2.5 per city, month and local hour over the
    last `days` days, the newest RECENT_HOURS hours of every city as they are)."""
    import pyarrow.parquet as pq

    buf = io.BytesIO(_fetch("city_hourly.parquet"))
    names = pq.read_schema(buf).names
    value = "pm25_best" if "pm25_best" in names else "pm25"  # before Fix 1: CAMS
    buf.seek(0)
    kind = ["pm25_provenance"] if "pm25_provenance" in names else []
    keep = ["city_code", "local_date", "local_hour", value]
    h = pd.read_parquet(buf, columns=keep + kind).rename(columns={value: "pm25"})
    h["local_date"] = pd.to_datetime(h["local_date"])
    recent = newest_hours(h, RECENT_HOURS)
    h = h[h["local_date"] > h["local_date"].max() - pd.Timedelta(days=days)]
    h["month"] = h["local_date"].dt.to_period("M").dt.to_timestamp()
    h = h.groupby(["city_code", "month", "local_hour"], as_index=False)["pm25"].mean()
    return h, recent


def newest_hours(h: pd.DataFrame, hours: int) -> pd.DataFrame:
    """The rows of the last `hours` hours up to the newest hour in the file."""
    at = h["local_date"] + pd.to_timedelta(h["local_hour"], unit="h")
    out = h[at > at.max() - pd.Timedelta(hours=hours)].copy()
    if "pm25_provenance" not in out.columns:  # data from before P0-2: not known, so not claimed
        out["pm25_provenance"] = "unavailable"
    return out.reset_index(drop=True)


def has(name: str) -> bool:
    """Is this table part of the current export? (Some appear only once data exists.)"""
    return name in metadata()["tables"]


def smoke_daily() -> pd.DataFrame:
    """Upwind smoke risk per city and day (Fix 3), from the old table if not yet published."""
    if has("upwind_smoke_daily"):
        return table("upwind_smoke_daily")
    old = table("fire_attribution_daily").rename(
        columns={
            "attribution_score": "smoke_risk_score",
            "attribution_band": "smoke_risk_band",
            "pm25_mean": "pm25_best_mean",
        }  # fmt: skip
    )
    old["smoke_risk_band"] = old["smoke_risk_band"].replace(
        {"Moderate": "Elevated", "Severe": "Very high"}
    )
    return old


# Same limit as airtrace.orchestration.freshness: two missed pipeline runs in a row.
STALE_AFTER_HOURS = 26


def data_age_hours(refreshed_at_utc: str, now=None) -> float:
    from datetime import UTC, datetime

    then = datetime.fromisoformat(refreshed_at_utc)
    then = then if then.tzinfo else then.replace(tzinfo=UTC)
    return ((now or datetime.now(UTC)) - then).total_seconds() / 3600


def alerts() -> dict | None:
    """Fix 6: alerts_daily.json (None for data published before the alerts existed)."""
    return _alerts(version())


@st.cache_data(ttl=6 * 3600, max_entries=2)
def _alerts(data_version: str) -> dict | None:
    try:
        return json.loads(_fetch("alerts_daily.json"))
    except (requests.RequestException, FileNotFoundError, ValueError):
        return None
