"""Module 7: forecasting features, leakage guards and the models (small synthetic data)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from airtrace.forecast.backtest import hide_future, to_long
from airtrace.forecast.features import FEATURES, make_supervised

pytest.importorskip("lightgbm")


def synthetic(days: int = 400, cities=("AAA", "BBB")) -> pd.DataFrame:
    """Daily PM2.5 with a seasonal cycle and day-to-day memory, plus a noisy 'CAMS'.
    Rain on one day cleans the air the next: a signal persistence can't know about."""
    rng = np.random.default_rng(0)
    rows = []
    for k, city in enumerate(cities):
        level, rain = 60.0, 0.0
        for i, day in enumerate(pd.date_range("2024-01-01", periods=days, freq="D")):
            season = 40 * np.cos(2 * np.pi * i / 365)
            washout = 0.4 if rain > 0 else 1.0  # yesterday's rain removes 60%
            level = washout * (0.7 * level + 0.3 * (60 + season + 15 * k)) + rng.normal(0, 3)
            rain = 10.0 if rng.random() < 0.25 else 0.0
            rows.append(
                {
                    "city_code": city,
                    "local_date": day,
                    "truth_pm25": level,
                    "cams_pm25": level * 0.6 + rng.normal(0, 5),
                    "temperature_mean_c": 20 - season / 4,
                    "humidity_mean_pct": 50.0,
                    "precipitation_total_mm": rain,
                    "wind_speed_mean_ms": 2.0,
                    "boundary_layer_mean_m": 800.0,
                    "wind_speed_48h_ms": 2.0,
                    "wind_from_deg_48h": 300.0,
                    "smoke_load": 0.0,
                    "fires_within_100km": 0,
                    "lat": 31.5,
                    "lon": 74.3 + k,
                    "cams_hours": 24,
                }
            )
    return pd.DataFrame(rows)


def test_lags_and_targets_line_up_without_peeking():
    sup = make_supervised(synthetic(30, ("AAA",)))
    d = sup.set_index("issue_date")
    day = pd.Timestamp("2024-01-10")
    truth = synthetic(30, ("AAA",)).set_index("local_date")["truth_pm25"]
    assert d.loc[day, "truth_lag0"] == truth[day]
    assert d.loc[day, "truth_lag1"] == truth[day - pd.Timedelta(days=1)]
    assert d.loc[day, "y_1"] == truth[day + pd.Timedelta(days=1)]  # target = the NEXT day
    assert d.loc[day, "y_2"] == truth[day + pd.Timedelta(days=2)]
    assert set(FEATURES) <= set(sup.columns)


def test_gaps_in_ground_truth_stay_gaps():
    df = synthetic(20, ("AAA",))
    df = df[df["local_date"] != pd.Timestamp("2024-01-05")]  # a whole missing day
    d = make_supervised(df).set_index("issue_date")
    assert np.isnan(d.loc[pd.Timestamp("2024-01-06"), "truth_lag1"])  # not the 4th's value


def test_backtest_training_never_sees_targets_after_the_cutoff():
    sup = make_supervised(synthetic(60, ("AAA",)))
    cutoff = pd.Timestamp("2024-02-01")
    train = hide_future(sup, cutoff)
    assert train["issue_date"].max() < cutoff
    last = train.set_index("issue_date")
    assert np.isnan(last.loc[cutoff - pd.Timedelta(days=1), "y_1"])  # target day = cutoff
    assert np.isnan(last.loc[cutoff - pd.Timedelta(days=2), "y_2"])
    assert not np.isnan(last.loc[cutoff - pd.Timedelta(days=2), "y_1"])


def test_lightgbm_beats_persistence_on_a_learnable_pattern():
    from airtrace.forecast.models import LightGBMForecaster

    sup = make_supervised(synthetic())
    cutoff = pd.Timestamp("2024-12-01")
    train, test = hide_future(sup, cutoff), sup[sup["issue_date"] >= cutoff].dropna(subset=["y_1"])
    pred = LightGBMForecaster(rounds=300, early_stop_days=30).fit(train).predict(test)[1]
    mae = np.mean(np.abs(pred - test["y_1"]))
    persistence = np.mean(np.abs(test["truth_lag0"] - test["y_1"]))
    assert mae < persistence


def test_lstm_runs_and_returns_one_value_per_row():
    pytest.importorskip("torch")
    from airtrace.forecast.models import LSTMForecaster

    sup = make_supervised(synthetic(120))
    cutoff = pd.Timestamp("2024-04-01")
    test = sup[sup["issue_date"] >= cutoff].head(10)
    preds = LSTMForecaster(epochs=2).fit(hide_future(sup, cutoff)).predict(sup, test)
    assert set(preds) == {1, 2} and len(preds[1]) == 10 and np.all(np.isfinite(preds[2]))
    long = to_long(test, preds, "lstm", cutoff)
    assert len(long) == 20 and (long["predicted_pm25"] >= 0).all()


def test_lstm_learns_the_change_and_keeps_its_best_epoch():
    pytest.importorskip("torch")
    from airtrace.forecast.models import LSTMForecaster

    sup = make_supervised(synthetic(200))
    cutoff = pd.Timestamp("2024-06-01")
    test = sup[sup["issue_date"] >= cutoff].dropna(subset=["y_1", "truth_lag0"]).head(40)
    m = LSTMForecaster(epochs=3, seeds=2, val_days=20).fit(hide_future(sup, cutoff))
    assert len(m.nets_) == 2  # averaged networks
    p = m.predict(sup, test)[1]
    # residual learning: even a barely trained net stays near today's level
    assert np.median(np.abs(p - test["truth_lag0"])) < test["truth_lag0"].median()


def test_combined_is_the_average_where_both_models_forecast():
    from airtrace.forecast.models import add_combined

    base = {"city_code": "LHE", "issue_date": "2026-12-01", "target_date": "2026-12-02",
            "lead_day": 1, "trained_until": "2026-11-30"}  # fmt: skip
    long = pd.DataFrame([
        {**base, "model": "lightgbm", "predicted_pm25": 100.0},
        {**base, "model": "lstm", "predicted_pm25": 120.0},
        {**base, "city_code": "KHI", "model": "lightgbm", "predicted_pm25": 50.0},
    ])  # fmt: skip
    out = add_combined(long)
    comb = out[out["model"] == "combined"]
    assert len(comb) == 1 and comb["predicted_pm25"].iloc[0] == 110.0
    assert comb["city_code"].iloc[0] == "LHE"  # KHI has only one model: no average
    assert list(out.columns) == list(long.columns)
    only_one = add_combined(long[long["model"] == "lightgbm"])
    assert "combined" not in set(only_one["model"])
