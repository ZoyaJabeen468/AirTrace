"""Turn the Gold table `fct_forecast_features` into a supervised learning table.

One row = one city on one ISSUE day D (the evening the forecast is made). Features only
use data known by the end of D; the targets are the observed daily PM2.5 on D+1 and D+2.

    truth_lag0/1/2    observed PM2.5 on D, D-1, D-2           (persistence information)
    truth_mean7       observed mean over the last 7 days
    cams_lag0/1       the CAMS model's PM2.5 on D, D-1
    cams_bias7        mean (observed - CAMS) over 7 days: how wrong CAMS has been lately
    weather / fire    on D (temperature, humidity, rain, wind, boundary layer, smoke load)
    calendar          day of year of the target as sin/cos (so 31 Dec is close to 1 Jan)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

HORIZONS = (1, 2)
TARGETS = [f"y_{h}" for h in HORIZONS]

WEATHER = [
    "temperature_mean_c",
    "humidity_mean_pct",
    "precipitation_total_mm",
    "wind_speed_mean_ms",
    "boundary_layer_mean_m",
    "wind_speed_48h_ms",
]

FEATURES = [
    "truth_lag0",
    "truth_lag1",
    "truth_lag2",
    "truth_mean7",
    "cams_lag0",
    "cams_lag1",
    "cams_bias7",
    *WEATHER,
    "wind_u48",
    "wind_v48",
    "log_smoke_load",
    "fires_within_100km",
    "doy_sin",
    "doy_cos",
    "lat",
    "lon",
]


def load_features(con) -> pd.DataFrame:
    """Read the Gold features table from a DuckDB connection.

    The session is set to UTC first, like dbt's: DuckDB turns timestamps into dates in
    the session's time zone, so a laptop on Pakistan time would shift every day.
    """
    con.execute("SET TimeZone = 'UTC'")
    df = con.execute("select * from airtrace_gold.fct_forecast_features").df()
    df["local_date"] = pd.to_datetime(df["local_date"])
    return df


def _per_city(g: pd.DataFrame) -> pd.DataFrame:
    # A continuous daily index: shift(1) must mean "the day before", even across gaps.
    g = g.set_index("local_date").asfreq("D")
    g["city_code"] = g["city_code"].ffill().bfill()
    t, cams = g["truth_pm25"], g["cams_pm25"]
    out = pd.DataFrame(index=g.index)
    out["city_code"] = g["city_code"]
    out["truth_lag0"] = t
    out["truth_lag1"] = t.shift(1)
    out["truth_lag2"] = t.shift(2)
    out["truth_mean7"] = t.rolling(7, min_periods=3).mean()
    out["cams_lag0"] = cams
    out["cams_lag1"] = cams.shift(1)
    out["cams_bias7"] = (t - cams).rolling(7, min_periods=3).mean()
    for col in [*WEATHER, "fires_within_100km", "lat", "lon"]:
        out[col] = g[col]
    rad = np.deg2rad(g["wind_from_deg_48h"])
    # components of the direction the wind blows TOWARDS (as in Module 6)
    out["wind_u48"] = -g["wind_speed_48h_ms"] * np.sin(rad)
    out["wind_v48"] = -g["wind_speed_48h_ms"] * np.cos(rad)
    out["log_smoke_load"] = np.log1p(g["smoke_load"])
    target_day = (out.index + pd.Timedelta(days=1)).dayofyear
    out["doy_sin"] = np.sin(2 * np.pi * target_day / 365.25)
    out["doy_cos"] = np.cos(2 * np.pi * target_day / 365.25)
    for h in HORIZONS:
        out[f"y_{h}"] = t.shift(-h)  # observed PM2.5 h days AFTER the issue day
    return out


def make_supervised(df: pd.DataFrame) -> pd.DataFrame:
    """Lags and targets per city. Returns one row per (city, issue_date)."""
    parts = [_per_city(g) for _, g in df.sort_values("local_date").groupby("city_code")]
    out = pd.concat(parts).rename_axis("issue_date").reset_index()
    out = out[out[[c for c in FEATURES if c.startswith("cams")]].notna().any(axis=1)]
    return out.reset_index(drop=True)
