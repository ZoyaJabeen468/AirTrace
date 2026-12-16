"""Fix 1: sensor calibration rules (synthetic data; no warehouse needed)."""

from __future__ import annotations

import csv

import numpy as np
import pytest

from airtrace.quality import calibration as cal


def synthetic(n=3000, slope=0.7, rh_coef=-0.3, intercept=30.0, noise=5.0, seed=1):
    rng = np.random.default_rng(seed)
    x = rng.gamma(2.0, 40.0, n)  # raw sensor readings
    rh = rng.uniform(20, 95, n)
    y = slope * x + rh_coef * rh + intercept + rng.normal(0, noise, n)  # "reference"
    return {"x": x, "rh": rh, "y": np.maximum(y, 0)}


def test_fit_recovers_known_coefficients():
    d = synthetic()
    f = cal.fit_model("linear_rh", d["x"], d["rh"], d["y"])
    assert f.slope == pytest.approx(0.7, abs=0.02)
    assert f.rh_coef == pytest.approx(-0.3, abs=0.03)
    assert f.intercept == pytest.approx(30, abs=2.5)


def test_calibrated_values_never_go_negative():
    f = cal.Fit("linear", slope=1.0, intercept=-50.0)
    assert f.apply(np.array([10.0]), np.array([50.0]))[0] == 0.0


def test_a_biased_provider_gets_calibrated_on_held_out_hours():
    r = cal.calibrate_provider(synthetic())
    assert r["model"] == "linear_rh"
    assert r["test_mae"]["linear_rh"] < 0.5 * r["test_mae"]["raw"]
    assert r["train_hours"] + r["test_hours"] == r["hours"]


def test_an_accurate_provider_is_left_raw():
    # readings already match the reference: no calibration can win by 10 %
    d = synthetic(slope=1.0, rh_coef=0.0, intercept=0.0, noise=2.0)
    d["y"] = d["x"] + np.random.default_rng(2).normal(0, 2.0, len(d["x"]))
    assert cal.calibrate_provider(d)["model"] == "raw"


def test_too_few_paired_hours_means_no_calibration():
    assert cal.calibrate_provider(synthetic(n=300))["model"] == "raw"


@pytest.mark.parametrize(
    ("test_mae", "expected"),
    [
        ({"raw": 40, "linear": 30, "linear_rh": 29.8}, "linear"),  # simpler within 2 %
        ({"raw": 40, "linear": 32, "linear_rh": 28}, "linear_rh"),  # clearly better
        ({"raw": 40, "linear": 37, "linear_rh": 36.5}, "raw"),  # < 10 % gain
    ],
)
def test_choice_rules(test_mae, expected):
    assert cal.choose(test_mae) == expected


def test_epa_formula_is_continuous_at_its_breakpoints():
    rh = np.full(2, 50.0)
    for bp in (30.0, 50.0, 210.0, 260.0):
        a, b = cal.epa_purpleair(np.array([bp - 1e-6, bp + 1e-6]), rh)
        assert a == pytest.approx(b, abs=1e-3)


def test_seed_matches_what_dbt_expects(tmp_path):
    results = {"Acme": cal.calibrate_provider(synthetic())}
    path = tmp_path / "sensor_calibration.csv"
    cal.write_seed(results, path)
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert rows[0]["provider"] == "Acme" and rows[0]["model"] == "linear_rh"
    assert set(rows[0]) >= {"provider", "model", "slope", "rh_coef", "intercept"}


def test_committed_seed_is_valid():
    rows = list(csv.DictReader(cal.SEED.open(encoding="utf-8")))
    assert rows, "dbt/seeds/sensor_calibration.csv must exist"
    for r in rows:
        assert r["model"] in {"raw", "linear", "linear_rh"}
        if r["model"] != "raw":  # a used calibration must have beaten raw by 10 %
            assert float(r["test_mae_calibrated"]) <= 0.9 * float(r["test_mae_raw"])
