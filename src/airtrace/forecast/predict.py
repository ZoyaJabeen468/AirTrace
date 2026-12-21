"""Issue today's forecasts (Module 7 FE-1 for our own models).

    python -m airtrace.forecast.predict [--models lightgbm lstm]

Trains on all history, then forecasts D+1 and D+2 from the latest COMPLETE local day D
(at least 20 hours of CAMS data, so a half-finished day isn't mistaken for a clean one).
Each run adds one file under data/forecast/issued/issue_date=D/. Nothing is overwritten:
forecasts are stored before the truth is known, so they can be scored honestly later.

P0.3 step 1, input provenance. Every forecast row also records what the models could see
when it was made (`provenance`). These columns DESCRIBE the inputs; nothing here changes
the features, the models or the predictions:

    issued_at_utc               when this run made the forecast (the clock, UTC)
    truth_latest_date           newest local day with sensor truth (an official monitor or
                                3+ sensors for 18+ hours, as in int_city_truth_daily), on or
                                before the issue day
    truth_age_days              issue day - truth_latest_date (0 = truth for the issue day)
    truth_hours_on_issue_day    hours of sensor truth on the issue day (0-24), even if too
                                few to make a daily truth
    cams_hours_on_issue_day     hours of CAMS PM2.5 on the issue day (0-24)
    weather_source              weather product of the issue day's hours: era5 (reanalysis),
                                forecast_model, mixed, or empty if there was none
    input_day_status            complete    the issue day had ended, with truth and 24 CAMS hours
                                partial     the issue day had not ended when the forecast was
                                            made, or it lacks its own truth (truth is from the
                                            day before) or some CAMS hours
                                stale       the newest truth is older than the day before
                                unavailable no truth at all, or no CAMS hours on the issue day

Files issued before P0.3 have none of these columns except issued_at_utc; readers treat
them as "not recorded" (they were not measured then), never as "unavailable".
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime

import pandas as pd

from airtrace.common.config import get_settings
from airtrace.common.logging import get_logger
from airtrace.forecast.backtest import model_factory, to_long
from airtrace.forecast.features import load_features, make_supervised

log = get_logger("forecast.predict")

STALE_AFTER_DAYS = 1  # truth older than the day before the issue day = stale
FULL_DAY_HOURS = 24
PROVENANCE_COLUMNS = [
    "truth_latest_date",
    "truth_age_days",
    "truth_hours_on_issue_day",
    "cams_hours_on_issue_day",
    "weather_source",
    "input_day_status",
]


def latest_complete_day(features: pd.DataFrame, min_hours: int = 20) -> pd.Timestamp:
    full = features[features["cams_hours"] >= min_hours]
    per_day = full.groupby("local_date")["city_code"].nunique()
    return per_day[per_day >= per_day.max() * 0.8].index.max()


def read_issue_day_inputs(con, issue: pd.Timestamp) -> tuple[pd.Series, pd.Series]:
    """Per city on the issue day (Pakistan local day, UTC+5 as dbt's local_date): hours of
    sensor truth, and the weather products used. Empty Series if a table is missing."""
    day = issue.date()
    local = "cast(ts_utc + interval 5 hour as date)"
    try:
        truth = con.execute(
            f"select city_code, count(*) as n from airtrace_gold.fct_source_comparison_hourly "
            f"where best_truth_pm25 is not null and {local} = ? group by 1",
            [day],
        ).df()
        truth = truth.set_index("city_code")["n"]
    except Exception as exc:  # noqa: BLE001 - metadata only: never stop the forecast
        log.warning("Truth hours unknown (%s)", exc)
        truth = None
    try:
        weather = con.execute(
            f"select city_code, string_agg(distinct weather_product, ',' "
            f"order by weather_product) as products "
            f"from airtrace_staging.stg_weather_hourly "
            f"where not weather_is_missing and weather_product is not null and {local} = ? "
            f"group by 1",
            [day],
        ).df()
        weather = weather.set_index("city_code")["products"]
    except Exception as exc:  # noqa: BLE001
        log.warning("Weather source unknown (%s)", exc)
        weather = None
    return truth, weather


def weather_label(products) -> str | None:
    """era5 / forecast_model for one product, mixed for several, None for none."""
    if not isinstance(products, str) or not products:
        return None
    names = products.split(",")
    return names[0] if len(names) == 1 else "mixed"


def day_status(truth_age: float | None, cams_hours: int, day_ended: bool) -> str:
    if truth_age is None or pd.isna(truth_age) or cams_hours == 0:
        return "unavailable"
    if truth_age > STALE_AFTER_DAYS:
        return "stale"
    if not day_ended or truth_age > 0 or cams_hours < FULL_DAY_HOURS:
        return "partial"
    return "complete"


def provenance(
    features: pd.DataFrame,
    issue: pd.Timestamp,
    issued_at: datetime,
    cities,
    truth_hours: pd.Series | None,
    weather: pd.Series | None,
) -> pd.DataFrame:
    """One row per city: what the models could see on `issue` (see the module docstring).

    Only rows on or before the issue day are read, like the features themselves. Unknown
    values (a table missing) stay empty; a measured zero stays 0.
    """
    known = features[features["local_date"] <= issue]
    truth_days = known[known["truth_pm25"].notna()].groupby("city_code")["local_date"].max()
    cams = known[known["local_date"] == issue].set_index("city_code")["cams_hours"]
    # the local day ends at 24:00 Pakistan time = 19:00 UTC
    day_ended = pd.Timestamp(issued_at) >= issue + pd.Timedelta(hours=19)
    rows = []
    for city in sorted(set(cities)):
        latest = truth_days.get(city)
        age = (issue - latest).days if latest is not None else None
        cams_h = int(cams.get(city, 0) or 0) if pd.notna(cams.get(city, 0)) else 0
        rows.append(
            {
                "city_code": city,
                "truth_latest_date": latest.date() if latest is not None else None,
                "truth_age_days": age,
                "truth_hours_on_issue_day": (
                    int(truth_hours.get(city, 0)) if truth_hours is not None else None
                ),
                "cams_hours_on_issue_day": cams_h,
                "weather_source": weather_label(weather.get(city)) if weather is not None else None,
                "input_day_status": day_status(age, cams_h, day_ended),
            }
        )
    out = pd.DataFrame(rows, columns=["city_code", *PROVENANCE_COLUMNS])
    for col in ("truth_age_days", "truth_hours_on_issue_day", "cams_hours_on_issue_day"):
        out[col] = out[col].astype("Int64")
    return out


def issue_forecasts(
    features: pd.DataFrame,
    models: list[str],
    now: datetime,
    truth_hours: pd.Series | None = None,
    weather: pd.Series | None = None,
) -> pd.DataFrame | None:
    """The forecasts of one run (no file written), with their input provenance."""
    issue = latest_complete_day(features)
    sup = make_supervised(features[features["local_date"] <= issue])

    # forecast the cities with recent ground truth: the ones we can learn and check
    recent = sup[(sup["issue_date"] > issue - pd.Timedelta(days=30)) & sup["truth_lag0"].notna()]
    rows = sup[(sup["issue_date"] == issue) & sup["city_code"].isin(set(recent["city_code"]))]
    if rows.empty:
        log.error("No city has recent ground truth: nothing to forecast")
        return None

    out = []
    for name in models:
        try:
            model = model_factory(name).fit(sup)
        except ImportError as exc:  # e.g. torch not installed: issue the others
            log.warning("Skipping %s: %s", name, exc)
            continue
        preds = model.predict(sup, rows) if name == "lstm" else model.predict(rows)
        out.append(to_long(rows, preds, name, issue))
    from airtrace.forecast.models import add_combined

    result = add_combined(pd.concat(out, ignore_index=True))
    result["issued_at_utc"] = now
    prov = provenance(features, issue, now, rows["city_code"], truth_hours, weather)
    return result.merge(prov, on="city_code", how="left", validate="many_to_one")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models", nargs="+", default=["lightgbm", "lstm"])
    args = parser.parse_args(argv)

    import duckdb

    s = get_settings()
    with duckdb.connect(str(s.data_dir / "warehouse.duckdb"), read_only=True) as con:
        features = load_features(con)
        issue = latest_complete_day(features)
        truth_hours, weather = read_issue_day_inputs(con, issue)

    now = datetime.now(UTC).replace(microsecond=0, tzinfo=None)
    result = issue_forecasts(features, args.models, now, truth_hours, weather)
    if result is None:
        return 1
    issue = pd.Timestamp(result["issue_date"].iloc[0])

    folder = s.data_dir / "forecast" / "issued" / f"issue_date={issue.date()}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"forecasts__{now:%Y%m%dT%H%M%SZ}.parquet"
    result.to_parquet(path, index=False)
    log.info(
        "Issued %d forecasts for %d cities from %s -> %s (inputs: %s)",
        len(result),
        result["city_code"].nunique(),
        issue.date(),
        path,
        result.drop_duplicates("city_code")["input_day_status"].value_counts().to_dict(),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
