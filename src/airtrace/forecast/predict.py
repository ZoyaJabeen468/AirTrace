"""Issue today's forecasts (Module 7 FE-1 for our own models).

    python -m airtrace.forecast.predict [--models lightgbm lstm]

Trains on all history, then forecasts D+1 and D+2 from the latest COMPLETE local day D
(at least 20 hours of CAMS data, so a half-finished day isn't mistaken for a clean one).
Each run adds one file under data/forecast/issued/issue_date=D/. Nothing is overwritten:
forecasts are stored before the truth is known, so they can be scored honestly later.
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


def latest_complete_day(features: pd.DataFrame, min_hours: int = 20) -> pd.Timestamp:
    full = features[features["cams_hours"] >= min_hours]
    per_day = full.groupby("local_date")["city_code"].nunique()
    return per_day[per_day >= per_day.max() * 0.8].index.max()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models", nargs="+", default=["lightgbm", "lstm"])
    args = parser.parse_args(argv)

    import duckdb

    s = get_settings()
    with duckdb.connect(str(s.data_dir / "warehouse.duckdb"), read_only=True) as con:
        features = load_features(con)
    issue = latest_complete_day(features)
    sup = make_supervised(features[features["local_date"] <= issue])

    # forecast the cities with recent ground truth: the ones we can learn and check
    recent = sup[(sup["issue_date"] > issue - pd.Timedelta(days=30)) & sup["truth_lag0"].notna()]
    rows = sup[(sup["issue_date"] == issue) & sup["city_code"].isin(set(recent["city_code"]))]
    if rows.empty:
        log.error("No city has recent ground truth: nothing to forecast")
        return 1

    now = datetime.now(UTC).replace(microsecond=0, tzinfo=None)
    out = []
    for name in args.models:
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

    folder = s.data_dir / "forecast" / "issued" / f"issue_date={issue.date()}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"forecasts__{now:%Y%m%dT%H%M%SZ}.parquet"
    result.to_parquet(path, index=False)
    log.info(
        "Issued %d forecasts for %d cities from %s -> %s",
        len(result),
        rows["city_code"].nunique(),
        issue.date(),
        path,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
