"""Building blocks shared by all collectors."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime

import requests

from airtrace.common.config import CityConfig, Settings


@dataclass
class RawFile:
    """One raw file produced by a collector, before compression and storage."""

    name: str  # e.g. "air_quality" or "VIIRS_NOAA20_NRT"
    ext: str  # "json" or "csv"
    data: bytes
    records: int  # rough row count, for the run manifest
    meta: dict = field(default_factory=dict)


@dataclass
class Context:
    """Everything a collector needs, passed in explicitly (easy to fake in tests)."""

    settings: Settings
    cities: CityConfig
    session: requests.Session
    now: datetime  # one timestamp for the whole run, timezone-aware UTC


def envelope(source: str, ctx: Context, request: dict, response) -> bytes:
    """Wrap a raw API response with metadata about how it was obtained.

    The response itself is stored exactly as the API returned it. `_meta`
    records the request and fetch time, which later lets Silver tell an
    observation from a forecast (lineage).
    """
    doc = {
        "_meta": {
            "source": source,
            "fetched_at": ctx.now.isoformat(),
            "request": request,
        },
        "response": response,
    }
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
