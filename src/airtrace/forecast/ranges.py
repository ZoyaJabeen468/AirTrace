"""P0.3 step 5: a range from past errors for each city and lead day, and whether it works.

A range is the forecast times the 10th and 90th percentile of (observed / forecast) in past
backtest forecasts, so about 8 in 10 past values fell inside. It describes past errors; it is
not a probability for one forecast, and no forecast value is changed.

It may be shown only where it passed a check on months it had not seen (`status` = shown):

* learned from forecasts whose target day was before the month being tested, July 2026 on;
* 75-90 % of the tested values inside (the target is 80 %), and at least 70 % in October to
  December, so that easy summer months cannot hide a bad smog season;
* at least 50 tested forecasts in 4 weeks, both overall and in October to December.

These limits were written down before any result was seen. Learning and testing stop before
21 Dec 2026, so live forecasts from that day on are an untouched test (`live_*`). Once there
are 50 of them in 4 weeks, a range that held fewer than 70 % is no longer shown.

Only forecasts made from a complete day of data are used, live or backtest: the range says
nothing about forecasts from late, partial or missing sensor data.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from airtrace.forecast.quality import MIN_FORECASTS, MIN_WEEKS, PROSPECTIVE_FROM

MODEL = "combined"  # the forecast the public pages show
QUANTILES = (0.10, 0.90)
TEST_FROM = pd.Timestamp("2026-07-01")
SMOG_MONTHS = (10, 11, 12)
WITHIN_PCT = (75.0, 90.0)
SMOG_MIN_PCT = 70.0
LIVE_MIN_PCT = 70.0


def ratios(past: pd.DataFrame) -> tuple[float, float]:
    """(low, high): observed / forecast at the two quantiles."""
    r = past["observed_pm25"] / past["predicted_pm25"].clip(lower=1)
    lo, hi = np.quantile(r.to_numpy(float), QUANTILES)
    return float(lo), float(hi)


def enough(d: pd.DataFrame) -> bool:
    return len(d) >= MIN_FORECASTS and d["week"].nunique() >= MIN_WEEKS


def inside(d: pd.DataFrame, lo: float, hi: float) -> pd.Series:
    p = d["predicted_pm25"].clip(lower=1)
    return d["observed_pm25"].between(p * lo, p * hi)


def held_out(past: pd.DataFrame) -> pd.DataFrame:
    """Each month from TEST_FROM, judged by a range learned only from earlier target days."""
    out = []
    for month in pd.date_range(TEST_FROM, PROSPECTIVE_FROM, freq="MS"):
        known = past[past["target_date"] < month]
        test = past[past["issue_date"].between(month, month + pd.offsets.MonthEnd(1))]
        if len(test) and enough(known):
            out.append(test.assign(within=inside(test, *ratios(known))))
    return pd.concat(out) if out else past.iloc[0:0].assign(within=False)


def decide(tested: pd.DataFrame, live: pd.DataFrame) -> str:
    """shown, too_few, failed_check or failed_live."""
    smog = tested[tested["issue_date"].dt.month.isin(SMOG_MONTHS)]
    if not (enough(tested) and enough(smog)):
        return "too_few"
    pct = 100 * tested["within"].mean()
    if not WITHIN_PCT[0] <= pct <= WITHIN_PCT[1] or 100 * smog["within"].mean() < SMOG_MIN_PCT:
        return "failed_check"
    if enough(live) and 100 * live["within"].mean() < LIVE_MIN_PCT:
        return "failed_live"
    return "shown"


def _counts(d: pd.DataFrame, name: str) -> dict:
    return {
        f"{name}_forecasts": len(d),
        f"{name}_weeks": d["week"].nunique(),
        f"{name}_within_pct": round(100 * float(d["within"].mean()), 1) if len(d) else np.nan,
    }


def forecast_ranges(scored: pd.DataFrame) -> pd.DataFrame:
    """One row per city and lead day, from quality.build's scored rows. The ratios are empty
    unless the range may be shown."""
    if scored.empty:
        return pd.DataFrame()
    d = scored[scored["model"].eq(MODEL) & scored["display_state"].eq("complete")]
    before = d["issue_date"].lt(PROSPECTIVE_FROM) & d["target_date"].lt(PROSPECTIVE_FROM)
    backtest = d[d["forecast_set"].eq("backtest") & before]
    real = d[d["forecast_set"].eq("live") & d["view"].eq("latest")]
    real = real[real["issue_date"].ge(PROSPECTIVE_FROM)]
    out = []
    for (city, lead), past in backtest.groupby(["city_code", "lead_day"]):
        tested = held_out(past)
        live = real[real["city_code"].eq(city) & real["lead_day"].eq(lead)]
        lo, hi = ratios(past)
        live = live.assign(within=inside(live, lo, hi))
        status = decide(tested, live)
        show = status == "shown"
        out.append(
            {
                "city_code": city,
                "model": MODEL,
                "lead_day": int(lead),
                "status": status,
                "low_ratio": round(lo, 3) if show else np.nan,
                "high_ratio": round(hi, 3) if show else np.nan,
                "past_forecasts": len(past),
                "past_weeks": past["week"].nunique(),
                "learned_until": past["target_date"].max().date(),
            }
            | _counts(tested, "tested")
            | _counts(tested[tested["issue_date"].dt.month.isin(SMOG_MONTHS)], "oct_dec")
            | _counts(live, "live")
        )
    return pd.DataFrame(out)
