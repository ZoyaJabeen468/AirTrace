"""Open-Meteo collectors: air quality (CAMS model) and weather. No API key needed.

Chapter 1: Module 1 FE-1 (air quality), FE-2 (weather), plus Module 7 FE-1
(storing published forecasts).

One request covers all 20 cities: Open-Meteo accepts comma-separated
coordinates and returns a list in the same order. City codes are saved in
`_meta` so Silver can map each element back to its city.

Each response holds both **past hours** (model analysis, our "observed" series)
and **future hours** (the forecast issued now). Saving it every run gives us
the forecast snapshots the scorecard needs. Those can't be downloaded later.
"""

from __future__ import annotations

from airtrace.ingestion.base import Context, RawFile, envelope
from airtrace.ingestion.http import DEFAULT_TIMEOUT

AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

AQ_VARIABLES = [
    "pm2_5",
    "pm10",
    "nitrogen_dioxide",
    "ozone",
    "sulphur_dioxide",
    "carbon_monoxide",
    "aerosol_optical_depth",
    "dust",
    "us_aqi",
]

WEATHER_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "surface_pressure",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "boundary_layer_height",  # low boundary layer = pollution trapped near the ground
]


def _city_params(ctx: Context) -> dict:
    cities = ctx.cities.cities
    return {
        "latitude": ",".join(f"{c.lat:.4f}" for c in cities),
        "longitude": ",".join(f"{c.lon:.4f}" for c in cities),
    }


def _fetch(ctx: Context, source: str, url: str, params: dict) -> RawFile:
    response = ctx.session.get(url, params=params, timeout=DEFAULT_TIMEOUT)
    response.raise_for_status()
    body = response.json()
    if isinstance(body, dict):  # a single city comes back as an object, not a list
        body = [body]
    hours = sum(len(item.get("hourly", {}).get("time", [])) for item in body)
    request = {"url": url, "params": params, "city_codes": [c.code for c in ctx.cities.cities]}
    return RawFile(
        name=source,
        ext="json",
        data=envelope(source, ctx, request, body),
        records=hours,
        meta={"cities": len(body)},
    )


def collect_air_quality(ctx: Context, past_days: int = 3, forecast_days: int = 5) -> list[RawFile]:
    params = {
        **_city_params(ctx),
        "hourly": ",".join(AQ_VARIABLES),
        "past_days": past_days,
        "forecast_days": forecast_days,
        "timezone": "UTC",
        "domains": "cams_global",
    }
    return [_fetch(ctx, "air_quality", AQ_URL, params)]


def collect_weather(ctx: Context, past_days: int = 3, forecast_days: int = 3) -> list[RawFile]:
    params = {
        **_city_params(ctx),
        "hourly": ",".join(WEATHER_VARIABLES),
        "past_days": past_days,
        "forecast_days": forecast_days,
        "timezone": "UTC",
        "wind_speed_unit": "ms",
    }
    return [_fetch(ctx, "weather", WEATHER_URL, params)]


# ---------- history (used by the backfill, M1 FE-4) ----------

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"  # ERA5 reanalysis


def fetch_air_quality_range(ctx: Context, start: str, end: str) -> RawFile:
    """Hourly CAMS air quality for all cities between two dates (inclusive)."""
    params = {
        **_city_params(ctx),
        "hourly": ",".join(AQ_VARIABLES),
        "start_date": start,
        "end_date": end,
        "timezone": "UTC",
        "domains": "cams_global",
    }
    return _fetch(ctx, "air_quality", AQ_URL, params)


def fetch_weather_range(ctx: Context, start: str, end: str) -> RawFile:
    """Hourly ERA5 reanalysis weather for all cities between two dates (inclusive).

    ERA5 is the scientific standard for past weather: observations blended
    into a physics model, on a consistent grid going back to 1940.
    """
    params = {
        **_city_params(ctx),
        "hourly": ",".join(WEATHER_VARIABLES),
        "start_date": start,
        "end_date": end,
        "timezone": "UTC",
        "wind_speed_unit": "ms",
    }
    return _fetch(ctx, "weather", ARCHIVE_URL, params)
