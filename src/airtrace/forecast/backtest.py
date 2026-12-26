"""Walk-forward backtest (Module 7 FE-2/FE-3).

    python -m airtrace.forecast.backtest [--start 2025-11-01] [--models lightgbm lstm]

Pretends to live through each month from `start` onwards: train on everything known
before the month began, forecast every day of that month, then move on. No model ever
sees the future. In particular, a training row whose TARGET day falls in the test month
has its target hidden.

It stops before TEST_PERIOD_FROM (P0.3 step 7). Results of this test are what we choose models
and settings with, so the days kept for judging the real forecasts must not be in it.

Writes data/forecast/backtest/predictions.parquet (one row per model, city, issue day and
lead day), which dbt scores in fct_forecast_scorecard.
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import UTC, datetime

import pandas as pd

from airtrace.common.config import get_settings
from airtrace.common.logging import get_logger
from airtrace.forecast.features import HORIZONS, load_features, make_supervised

log = get_logger("forecast.backtest")

# Days from here on only judge the forecasts we really issued (docs/DATA_QUALITY.md, "The test
# period"). Moving it forward uses up those days: do it only with a new, later period.
TEST_PERIOD_FROM = pd.Timestamp("2026-12-21")


def model_factory(name: str):
    from airtrace.forecast.models import LightGBMForecaster, LSTMForecaster

    return {"lightgbm": LightGBMForecaster, "lstm": LSTMForecaster}[name]()


def hide_future(sup: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Training data as it looked on `cutoff`: rows before it, targets after it hidden."""
    train = sup[sup["issue_date"] < cutoff].copy()
    for h in HORIZONS:
        train.loc[train["issue_date"] + pd.Timedelta(days=h) >= cutoff, f"y_{h}"] = float("nan")
    return train


def to_long(rows: pd.DataFrame, preds: dict, model: str, trained_until) -> pd.DataFrame:
    parts = []
    for h, p in preds.items():
        parts.append(
            pd.DataFrame(
                {
                    "model": model,
                    "city_code": rows["city_code"].to_numpy(),
                    "issue_date": rows["issue_date"].dt.date.to_numpy(),
                    "target_date": (rows["issue_date"] + pd.Timedelta(days=h)).dt.date.to_numpy(),
                    "lead_day": h,
                    "predicted_pm25": p.clip(min=0),
                    "trained_until": trained_until.date(),
                }
            )
        )
    return pd.concat(parts, ignore_index=True)


def walk_forward(
    sup: pd.DataFrame, start: str, models: list[str], before: pd.Timestamp = TEST_PERIOD_FROM
) -> pd.DataFrame:
    """Forecasts for target days before `before`, month by month."""
    # only forecast cities that have ground truth (others can't be scored or learned)
    cities = set(sup.loc[sup["truth_lag0"].notna(), "city_code"])
    sup = sup[sup["city_code"].isin(cities)]
    sup = sup[sup["issue_date"] < before]
    months = pd.date_range(start, sup["issue_date"].max(), freq="MS")
    out = []
    for m0 in months:
        m1 = m0 + pd.offsets.MonthBegin(1)
        train = hide_future(sup, m0)
        test = sup[(sup["issue_date"] >= m0) & (sup["issue_date"] < m1)]
        test = test[test["city_code"].isin(set(train.loc[train["y_1"].notna(), "city_code"]))]
        if test.empty:
            continue
        for name in models:
            t0 = time.monotonic()
            model = model_factory(name).fit(train)
            if name == "lstm":
                preds = model.predict(sup[sup["issue_date"] < m1], test)
            else:
                preds = model.predict(test)
            out.append(to_long(test, preds, name, m0 - pd.Timedelta(days=1)))
            log.info(
                "%s %-8s trained in %4.0f s, %d forecasts",
                m0.date(),
                name,
                time.monotonic() - t0,
                len(test) * len(HORIZONS),
            )
    from airtrace.forecast.models import add_combined

    long = pd.concat(out, ignore_index=True)
    # the last issue days reach into the test period with one or both of their target days
    long = long[pd.to_datetime(long["target_date"]) < before].reset_index(drop=True)
    return add_combined(long)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", default="2025-11-01")
    parser.add_argument("--models", nargs="+", default=["lightgbm", "lstm"])
    args = parser.parse_args(argv)

    import duckdb

    s = get_settings()
    with duckdb.connect(str(s.data_dir / "warehouse.duckdb"), read_only=True) as con:
        sup = make_supervised(load_features(con))
    preds = walk_forward(sup, args.start, args.models)
    preds["run_at_utc"] = datetime.now(UTC).replace(tzinfo=None)
    out = s.data_dir / "forecast" / "backtest" / "predictions.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    preds.to_parquet(out, index=False)
    log.info("Wrote %d backtest forecasts to %s", len(preds), out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
