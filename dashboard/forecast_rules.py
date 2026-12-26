"""P0.3 step 2: which of our model forecasts the public pages show, and how.

Every forecast we issue records what the models could see (P0.3 step 1, see
airtrace.forecast.predict). In backtests, forecasts made without recent sensor truth were
clearly worse, so the public pages do not show them as an ordinary "Our forecast":

* complete      shown normally, with when it was made and from which data
* partial       shown with a warning (the issue day's data was not complete yet)
* dated         newest sensor truth exactly 2 days old: shown with a warning
* stale         newest sensor truth more than 2 days old: withheld, reason given
* unavailable   inputs were missing: withheld, reason given
* not_recorded  issued before P0.3, inputs were never written down: shown with that note;
                never guessed from today's data and never counted as stale
* unknown       a status this dashboard does not know: shown, "could not be read"
* cams          not our model (CAMS): always shown, labelled as the computer estimate

Nothing here changes a forecast value: the experts' page keeps every model's number, with
the state next to it. Pure pandas (no Streamlit), so it is unit-tested.
"""

from __future__ import annotations

import pandas as pd

TRUTH_MAX_AGE_DAYS = 2  # newer sensor truth than this, or the forecast is withheld
# a result is judged from this many forecasts and weeks on (airtrace.forecast.quality; a test
# keeps them in step)
MIN_FORECASTS = 50
MIN_WEEKS = 4
OUR_MODELS = ("combined", "lightgbm", "lstm")
PROVENANCE = (
    "issued_at_utc",
    "truth_latest_date",
    "truth_age_days",
    "truth_hours_on_issue_day",
    "cams_hours_on_issue_day",
    "weather_source",
    "input_day_status",
)
WITHHELD = ("stale", "unavailable")
WARNED = ("partial", "dated")
NOTED = ("not_recorded", "unknown")  # shown, with a note that freshness is not known


def _missing(v) -> bool:
    return v is None or (not isinstance(v, str) and pd.isna(v))


def display_state(model, status, truth_age) -> str:
    """The state of one forecast row (see the module docstring)."""
    if model not in OUR_MODELS:
        return "cams"
    status = None if _missing(status) else str(status)
    age = None if _missing(truth_age) else int(truth_age)
    if status == "unavailable":
        return "unavailable"
    if age is not None and age > TRUTH_MAX_AGE_DAYS:
        return "stale"
    if status is None or status == "not_recorded":
        return "not_recorded"  # unknown history, never classified with today's data
    if status == "stale":  # the pipeline's "stale" = older than the day before: here 2 days
        return "stale" if age is None else "dated"
    if status in ("partial", "complete"):
        return status
    return "unknown"


def alert_state(source, status, age) -> str | None:
    """P0.3: the input state of the forecast behind a smog-alert outlook row, from the
    provenance the alert feed recorded for that forecast; None for corrected-CAMS rows
    (not our forecast). The feed's builder (daily_alerts.input_state) uses the same rule."""
    if source != "forecast":
        return None
    return display_state("combined", status, age)


def with_alert_states(outlook: pd.DataFrame) -> pd.DataFrame:
    """The alert outlook plus `input_state` (feeds from before P0.3: not_recorded)."""
    out = outlook.copy()
    fields = ("forecast_input_day_status", "forecast_truth_age_days", "forecast_truth_latest_date")
    for col in fields:
        if col not in out.columns:
            out[col] = pd.NA
    out["input_state"] = [
        alert_state(s, st, a)
        for s, st, a in zip(
            out["source"],
            out["forecast_input_day_status"],
            out["forecast_truth_age_days"],
            strict=True,
        )
    ]
    return out


def public(state: str) -> bool:
    """May the public pages show this forecast's number as our forecast?"""
    return state not in WITHHELD


def public_label(state: str) -> str:
    """'shown', 'warned', 'noted' or 'withheld' (the experts' page says which)."""
    if state in WITHHELD:
        return "withheld"
    if state in WARNED:
        return "warned"
    return "noted" if state in NOTED else "shown"


def with_states(fc: pd.DataFrame) -> pd.DataFrame:
    """forecasts_latest plus a `display_state` column. Data published before P0.3 has none
    of the provenance columns: they are added empty, so those rows read as not_recorded."""
    out = fc.copy()
    for col in PROVENANCE:
        if col not in out.columns:
            out[col] = pd.NA
    out["display_state"] = [
        display_state(m, s, a)
        for m, s, a in zip(
            out["model"], out["input_day_status"], out["truth_age_days"], strict=True
        )
    ]
    return out


def our_model(fc: pd.DataFrame) -> str | None:
    """The one forecast everyone sees: combined (or LightGBM in data from before Fix 7)."""
    models = set(fc["model"])
    return next((m for m in ("combined", "lightgbm") if m in models), None)


def city_forecast(fc: pd.DataFrame, code: str, since) -> tuple[pd.DataFrame, pd.Series | None]:
    """The city page's forecast: rows of our model and CAMS for `code` from day `since` on,
    with `display_state`, and the provenance row of our forecast (None if there is none).
    Withheld rows stay in the result: the page shows the reason instead of the number."""
    if fc is None or fc.empty:
        return pd.DataFrame(columns=["model", "target_date", "predicted_pm25"]), None
    f = with_states(fc)
    f = f[(f["city_code"] == code) & (pd.to_datetime(f["target_date"]) >= pd.Timestamp(since))]
    ours = our_model(f)
    f = f[f["model"].isin([ours, "cams"])]
    mine = f[f["model"] == ours]
    info = mine.sort_values("lead_day").iloc[0] if len(mine) else None
    return f, info


def past_results(skill: pd.DataFrame | None, ranges: pd.DataFrame | None, code: str) -> dict:
    """P0.3 step 5: what past tests say about our published forecast for one city:
    {lead_day: {evidence, mae, persistence_mae, status, low_ratio, high_ratio}}. Keys are
    missing where a table is not published yet. Backtest only: live results are too few."""
    out: dict[int, dict] = {}
    if skill is not None:
        s = skill[skill["forecast_set"].eq("backtest") & skill["model"].eq("combined")]
        for r in s[s["city_code"].eq(code)].to_dict("records"):
            keep = ("evidence", "mae", "persistence_mae")
            out.setdefault(int(r["lead_day"]), {}).update({k: r[k] for k in keep})
    if ranges is not None:
        g = ranges[ranges["city_code"].eq(code) & ranges["model"].eq("combined")]
        for r in g.to_dict("records"):
            keep = ("status", "low_ratio", "high_ratio")
            out.setdefault(int(r["lead_day"]), {}).update({k: r[k] for k in keep})
    return out


def past_range(value, past: dict) -> tuple[float, float] | None:
    """The range around one forecast, or None where it may not be shown."""
    lo, hi = past.get("low_ratio"), past.get("high_ratio")
    if past.get("status") != "shown" or _missing(lo) or _missing(hi) or _missing(value):
        return None
    return float(value) * lo, float(value) * hi


def city_states(fc: pd.DataFrame) -> pd.DataFrame:
    """Per city, the input state of our newest forecast (for the experts' table):
    city_code, display_state, public, truth_age_days, truth_latest_date, issued_at_utc."""
    f = with_states(fc)
    f = f[f["model"].isin(OUR_MODELS)]
    cols = ["city_code", "display_state", "truth_age_days", "truth_latest_date", "issued_at_utc"]
    if f.empty:
        return pd.DataFrame(columns=[*cols, "public"])
    # one run issues all three models together, so they share the state; take ours first
    f = f.assign(_o=f["model"].map({m: i for i, m in enumerate(OUR_MODELS)}))
    first = f.sort_values(["city_code", "_o", "lead_day"]).drop_duplicates("city_code")
    out = first[cols].reset_index(drop=True)
    out["public"] = out["display_state"].map(public_label)
    return out
