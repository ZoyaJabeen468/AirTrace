"""The test period from 21 December 2026 (P0.3 step 7): its days only judge the forecasts we
really issued. The past-year test must stop before it, and the forecast method and the rules for
judging must not change unnoticed while it runs."""

from __future__ import annotations

import ast
import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from airtrace.forecast import backtest, quality, ranges

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))

import forecast_rules  # noqa: E402

FORECAST = ROOT / "src" / "airtrace" / "forecast"
DBT = ROOT / "dbt" / "models"

# What the forecasts are made with. After a wanted change: write it down in docs/DATA_QUALITY.md
# ("The test period": what, when, why; results before and after it are then judged apart), and
# only then put the new fingerprint here. Comments, docstrings and layout do not count.
METHOD = {
    "models.py": "c6eb99bc70104eb7",
    "features.py": "63f20acaafd7e7c3",
    "predict.py: issue_forecasts": "dc50b0fa47fc3863",
    "fct_forecast_features.sql": "8631fb5a5c9edb23",
    "int_city_truth_daily.sql": "5f217fd9568402fa",
}


def fingerprint(name: str) -> str:
    file, _, function = name.partition(": ")
    if file.endswith(".sql"):
        text = next(DBT.rglob(file)).read_text(encoding="utf-8")
        text = " ".join(re.sub(r"--[^\n]*|\{#.*?#\}", "", text, flags=re.S).split())
    else:
        tree = ast.parse((FORECAST / file).read_text(encoding="utf-8"))
        if function:
            tree = next(n for n in tree.body if getattr(n, "name", "") == function)
        for node in ast.walk(tree):
            body = getattr(node, "body", None)
            if isinstance(body, list) and body and isinstance(body[0], ast.Expr):
                if isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                    node.body = body[1:] or [ast.Pass()]
        text = ast.unparse(tree)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


@pytest.mark.parametrize("name", METHOD)
def test_the_forecast_method_does_not_change_unnoticed(name):
    assert fingerprint(name) == METHOD[name], (
        f"{name} changed during the test period that began on 21 Dec 2026. If that is wanted, "
        "write it down in docs/DATA_QUALITY.md (The test period) first, then update METHOD here."
    )


def test_the_rules_for_judging_do_not_move():
    """Changing a limit after seeing the results would make them look better or worse."""
    assert backtest.TEST_PERIOD_FROM == quality.PROSPECTIVE_FROM == pd.Timestamp("2026-12-21")
    assert (quality.MIN_FORECASTS, quality.MIN_WEEKS) == (50, 4)
    assert (quality.BOOT_REPS, quality.SEED) == (2000, 20261222)
    assert forecast_rules.TRUTH_MAX_AGE_DAYS == 2
    assert ranges.QUANTILES == (0.1, 0.9) and ranges.WITHIN_PCT == (75, 90)
    assert (ranges.SMOG_MIN_PCT, ranges.LIVE_MIN_PCT) == (70, 70)
    # the website says the same limits as the evaluation uses
    page = (forecast_rules.MIN_FORECASTS, forecast_rules.MIN_WEEKS)
    assert page == (quality.MIN_FORECASTS, quality.MIN_WEEKS)


class Yesterday:
    """A stand-in model that remembers what it was trained and asked on."""

    seen: list = []

    def fit(self, train):
        Yesterday.seen.append(train["issue_date"].max())
        return self

    def predict(self, *rows):
        Yesterday.seen.append(rows[-1]["issue_date"].max())
        return {h: rows[-1]["truth_lag0"].to_numpy(float) for h in (1, 2)}


def test_the_past_year_test_stops_before_the_period(monkeypatch):
    monkeypatch.setattr(backtest, "model_factory", lambda name: Yesterday())
    days = pd.date_range("2026-10-01", "2027-02-10")
    sup = pd.DataFrame({"issue_date": days, "city_code": "LHE", "truth_lag0": np.arange(len(days))})
    sup["y_1"], sup["y_2"] = sup["truth_lag0"] + 1.0, sup["truth_lag0"] + 2.0
    models = ["lightgbm", "lstm"]

    Yesterday.seen = []
    now = backtest.walk_forward(sup, "2026-11-01", models)
    assert max(Yesterday.seen) < backtest.TEST_PERIOD_FROM  # nothing is even learned from it
    target = pd.to_datetime(now["target_date"])
    assert target.max() == pd.Timestamp("2026-12-20")
    assert set(now["model"]) == {"lightgbm", "lstm", "combined"}
    assert set(now.loc[pd.to_datetime(now["issue_date"]) == "2026-12-19", "lead_day"]) == {1}

    # and every forecast before it is exactly the one the full test makes
    full = backtest.walk_forward(sup, "2026-11-01", models, before=pd.Timestamp("2100-01-01"))
    assert pd.to_datetime(full["target_date"]).max() > backtest.TEST_PERIOD_FROM
    key = ["model", "city_code", "issue_date", "lead_day"]
    earlier = full[pd.to_datetime(full["target_date"]) < backtest.TEST_PERIOD_FROM]
    pd.testing.assert_frame_equal(
        now.sort_values(key).reset_index(drop=True), earlier.sort_values(key).reset_index(drop=True)
    )
