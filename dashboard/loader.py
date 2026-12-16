"""Load the open dataset for the dashboard: from the public Hugging Face repo when
AIRTRACE_DATA_URL is set (the deployed app), otherwise from data/open (a laptop).
Every table is cached for an hour, the pipeline refreshes twice a day anyway."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

import pandas as pd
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


@st.cache_data(ttl=3600, show_spinner="Loading data…")
def table(name: str) -> pd.DataFrame:
    df = pd.read_parquet(io.BytesIO(_fetch(f"{name}.parquet")))
    for col in ("local_date", "issue_date", "target_date", "month"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    if name == "city_daily" and "pm25_best_mean" not in df.columns:
        # data published before Fix 1: fall back to the raw model value
        df["pm25_best_mean"] = df["pm25_mean"]
        df["pm25_best_source"] = "cams"
    return df


@st.cache_data(ttl=3600)
def metadata() -> dict:
    return json.loads(_fetch("metadata.json"))


@st.cache_data(ttl=3600)
def readme() -> str:
    return _fetch("README.md").decode("utf-8")


def download_link(name: str) -> str | None:
    url = base_url()
    return f"{url}/{name}" if url else None


@st.cache_data(ttl=3600, show_spinner="Loading hourly data…")
def hour_by_month(days: int = 365) -> pd.DataFrame:
    """Average PM2.5 per city, month and local hour over the last `days` days (small)."""
    h = pd.read_parquet(
        io.BytesIO(_fetch("city_hourly.parquet")),
        columns=["city_code", "local_date", "local_hour", "pm25"],
    )
    h["local_date"] = pd.to_datetime(h["local_date"])
    h = h[h["local_date"] > h["local_date"].max() - pd.Timedelta(days=days)]
    h["month"] = h["local_date"].dt.to_period("M").dt.to_timestamp()
    return h.groupby(["city_code", "month", "local_hour"], as_index=False)["pm25"].mean()


def has(name: str) -> bool:
    """Is this table part of the current export? (Some appear only once data exists.)"""
    return name in metadata()["tables"]
