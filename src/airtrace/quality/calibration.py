"""Calibrate low-cost PM2.5 sensors against reference monitors (Fix 1).

    python -m airtrace.quality.calibration fit       # -> dbt/seeds/sensor_calibration.csv
                                                    #    + docs/CALIBRATION.md (part 1)
    python -m airtrace.quality.calibration evaluate  # -> docs/CALIBRATION.md (part 2):
                                                    #    is the CAMS adjustment any good?

Why: low-cost sensors are cheap optical counters. Each brand is off in its own way
(AirGradient reads high, Clarity and Hawa Nama low) and humidity makes particles swell.
Reference monitors (US Embassy / AirNow) are the yardstick, but they stopped reporting in
Feb 2026, so the calibration is fitted once on the years they overlapped and stored as a
dbt seed. Re-run `fit` if reference data returns.

Method, per provider:
1. Pair each hour's median of the provider's sensors with the reference monitors in the
   same city and hour (flagged readings removed), plus the city's relative humidity.
2. Split by time: the first 70 % of hours to fit, the last 30 % to test (never the reverse:
   a calibration must work on the future).
3. Candidates: raw (no change), linear (a*x + b), linear + humidity (a*x + c*RH + b).
   The US EPA PurpleAir formula is reported for comparison.
4. Keep a calibration only if it cuts the test MAE by >= 10 % vs raw; prefer the simpler
   model when two are within 2 %. Then refit the chosen model on all hours.
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from airtrace.common.config import PROJECT_ROOT, get_settings
from airtrace.common.logging import get_logger

log = get_logger("calibration")

SEED = PROJECT_ROOT / "dbt" / "seeds" / "sensor_calibration.csv"
REPORT = PROJECT_ROOT / "docs" / "CALIBRATION.md"
TRAIN_SHARE = 0.7
MIN_GAIN = 0.10  # a calibration must cut the test error by at least 10 %
SIMPLER_WITHIN = 0.02  # ...and the simpler model wins if within 2 % of the best
MIN_HOURS = 500  # fewer paired hours than this: don't calibrate at all

COLOCATED_SQL = """
with s as (
    select city_code, ts_utc, provider, is_reference_grade, pm25
    from airtrace_intermediate.int_sensor_hourly_flags
    where city_code is not null and not is_flagged
),
ref as (
    select city_code, ts_utc, median(pm25) as ref
    from s where is_reference_grade group by all
),
lc as (
    select city_code, ts_utc, provider, median(pm25) as x
    from s where not is_reference_grade group by all
),
w as (
    select city_code, ts_utc, humidity_pct as rh
    from airtrace_intermediate.int_city_hourly
)
select lc.provider, lc.city_code, lc.ts_utc, lc.x, ref.ref, w.rh
from lc
join ref using (city_code, ts_utc)
join w using (city_code, ts_utc)
where w.rh is not null
order by lc.provider, lc.ts_utc
"""


@dataclass
class Fit:
    model: str  # raw | linear | linear_rh
    slope: float = 1.0
    rh_coef: float = 0.0
    intercept: float = 0.0

    def apply(self, x: np.ndarray, rh: np.ndarray) -> np.ndarray:
        return np.maximum(self.slope * x + self.rh_coef * rh + self.intercept, 0.0)


def fit_model(model: str, x: np.ndarray, rh: np.ndarray, y: np.ndarray) -> Fit:
    if model == "raw":
        return Fit("raw")
    cols = [x, rh] if model == "linear_rh" else [x]
    beta, *_ = np.linalg.lstsq(np.column_stack([*cols, np.ones(len(x))]), y, rcond=None)
    if model == "linear_rh":
        return Fit(model, float(beta[0]), float(beta[1]), float(beta[2]))
    return Fit(model, float(beta[0]), 0.0, float(beta[1]))


def epa_purpleair(x: np.ndarray, rh: np.ndarray) -> np.ndarray:
    """US EPA correction for PurpleAir (Barkjohn et al. 2021, 2023 extension). Reference only."""
    low = 0.524 * x - 0.0862 * rh + 5.75
    mid = 0.786 * x - 0.0862 * rh + 5.75
    high = 0.69 * x + 8.84e-4 * x**2 + 2.97
    w1, w2 = x / 20 - 1.5, x / 50 - 4.2
    out = np.where(
        x < 30, low,
        np.where(x < 50, w1 * mid + (1 - w1) * low,
                 np.where(x < 210, mid, np.where(x < 260, w2 * high + (1 - w2) * mid, high))),
    )  # fmt: skip
    return np.maximum(out, 0.0)


def mae(pred: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean(np.abs(pred - y)))


def choose(test_mae: dict[str, float]) -> str:
    """The calibration to use, by the rules in the module docstring."""
    raw = test_mae["raw"]
    candidates = {m: e for m, e in test_mae.items() if m != "raw" and e <= raw * (1 - MIN_GAIN)}
    if not candidates:
        return "raw"
    best = min(candidates.values())
    for m in ("linear", "linear_rh"):  # simplest first
        if m in candidates and candidates[m] <= best * (1 + SIMPLER_WITHIN):
            return m
    return min(candidates, key=candidates.get)


def calibrate_provider(rows: dict[str, np.ndarray]) -> dict:
    """Fit, test and choose for one provider. `rows` arrays are in time order."""
    n = len(rows["y"])
    cut = int(n * TRAIN_SHARE)
    tr = {k: v[:cut] for k, v in rows.items()}
    te = {k: v[cut:] for k, v in rows.items()}
    test = {}
    for m in ("raw", "linear", "linear_rh"):
        f = fit_model(m, tr["x"], tr["rh"], tr["y"])
        test[m] = mae(f.apply(te["x"], te["rh"]), te["y"])
    epa = mae(epa_purpleair(te["x"], te["rh"]), te["y"])
    chosen = choose(test) if n >= MIN_HOURS else "raw"
    final = fit_model(chosen, rows["x"], rows["rh"], rows["y"])
    return {
        "model": chosen,
        "fit": final,
        "hours": n,
        "train_hours": cut,
        "test_hours": n - cut,
        "test_mae": test,
        "test_mae_epa": epa,
        "test_bias_raw": float(np.mean(te["x"] - te["y"])),
    }


def fit(con) -> dict[str, dict]:
    df = con.execute(COLOCATED_SQL).df()
    results = {}
    for provider, g in df.groupby("provider"):
        rows = {k: g[c].to_numpy(float) for k, c in (("x", "x"), ("rh", "rh"), ("y", "ref"))}
        r = calibrate_provider(rows)
        r["cities"] = sorted(g["city_code"].unique())
        r["period"] = (str(g["ts_utc"].min())[:10], str(g["ts_utc"].max())[:10])
        results[provider] = r
        log.info(
            "%-12s %5d h  test MAE raw %.1f -> %s %.1f",
            provider, r["hours"], r["test_mae"]["raw"], r["model"], r["test_mae"][r["model"]],
        )  # fmt: skip
    return results


def write_seed(results: dict[str, dict], path: Path = SEED) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fitted = datetime.now(UTC).strftime("%Y-%m-%d")
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(
            ["provider", "model", "slope", "rh_coef", "intercept", "paired_hours",
             "test_mae_raw", "test_mae_calibrated", "fitted_on"]
        )  # fmt: skip
        for provider, r in sorted(results.items()):
            f = r["fit"]
            w.writerow(
                [provider, r["model"], round(f.slope, 5), round(f.rh_coef, 5),
                 round(f.intercept, 4), r["hours"], round(r["test_mae"]["raw"], 2),
                 round(r["test_mae"][r["model"]], 2), fitted]
            )  # fmt: skip
    log.info("Wrote %s", path)


def report_part1(results: dict[str, dict]) -> str:
    lines = [
        "# Sensor calibration and best-truth PM2.5",
        "",
        "Generated by `python -m airtrace.quality.calibration`. Do not edit by hand.",
        "",
        "## Part 1: low-cost sensors vs reference monitors",
        "",
        "Each provider's hourly median is paired with the reference monitors in the same city "
        "and hour. The first 70 % of hours fit the calibration, the last 30 % test it. A "
        f"calibration is used only if it cuts the test error by at least {MIN_GAIN:.0%}.",
        "",
        "| Provider | Paired hours | Cities | Period | Raw bias | Test MAE raw | linear | "
        "linear + RH | EPA formula | **Used** |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for p, r in sorted(results.items()):
        t = r["test_mae"]
        lines.append(
            f"| {p} | {r['hours']:,} | {', '.join(r['cities'])} | {r['period'][0]} to "
            f"{r['period'][1]} | {r['test_bias_raw']:+.1f} | {t['raw']:.1f} | {t['linear']:.1f} "
            f"| {t['linear_rh']:.1f} | {r['test_mae_epa']:.1f} | **{r['model']}** |"
        )
    lines += ["", "Final coefficients (refitted on all paired hours), µg/m³ and % RH:", ""]
    lines += ["| Provider | Formula |", "|---|---|"]
    for p, r in sorted(results.items()):
        f = r["fit"]
        if r["model"] == "raw":
            formula = "no change (calibration did not beat the raw readings)"
        else:
            rh = f" {f.rh_coef:+.3f} × RH" if r["model"] == "linear_rh" else ""
            formula = f"max(0, {f.slope:.3f} × raw{rh} {f.intercept:+.2f})"
        lines.append(f"| {p} | {formula} |")
    lines += [
        "",
        "**Limits.** The fits come from the cities and years where reference monitors existed "
        "(mainly Islamabad, Lahore, Karachi) and are applied to every city. Humidity is the "
        "city's modelled RH, not the sensor's own. Reference monitors stopped in Feb 2026, so "
        "the calibration cannot be re-checked until they return.",
        "",
    ]
    return "\n".join(lines)


# ----------------------------------------------------------------- part 2: CAMS adjustment
DAILY_SQL = """
select x.city_code, cast(x.ts_utc + interval 5 hour as date) as d,
       sum(x.best_truth_pm25) as t, sum(x.cams_pm25) as m, count(*) as n
from airtrace_gold.fct_source_comparison_hourly as x
where x.best_truth_pm25 is not null and x.cams_pm25 is not null
group by all
"""


def evaluate_cams_adjustment(con, window: int = 30, min_hours: int = 72) -> list[dict]:
    """Leave-one-city-out: pretend a sensor city has no sensors, adjust its CAMS with the
    national ratio of the *other* cities, and compare with its real (calibrated) truth."""
    import pandas as pd

    d = con.execute(DAILY_SQL).df()
    d["d"] = pd.to_datetime(d["d"])
    days = d[d["n"] >= 18].assign(truth=lambda x: x.t / x.n, cams=lambda x: x.m / x.n)
    out = []
    for city in sorted(days["city_code"].unique()):
        tgt = days[days["city_code"] == city]
        pool = (
            d[d["city_code"] != city].groupby("d")[["t", "m", "n"]].sum().asfreq("D", fill_value=0)
        )
        roll = pool.rolling(window, min_periods=1).sum()
        ratio = (roll["t"] / roll["m"]).where(roll["n"] >= min_hours).clip(0.5, 3)
        r = tgt["d"].map(ratio)
        ok = r.notna()
        if not ok.any():
            continue
        out.append(
            {
                "city": city,
                "days": int(ok.sum()),
                "mae_raw": mae(tgt["cams"][ok].to_numpy(), tgt["truth"][ok].to_numpy()),
                "mae_adjusted": mae((tgt["cams"] * r)[ok].to_numpy(), tgt["truth"][ok].to_numpy()),
            }
        )
    return out


def report_part2(rows: list[dict]) -> str:
    days = sum(r["days"] for r in rows)
    raw = sum(r["mae_raw"] * r["days"] for r in rows) / days
    adj = sum(r["mae_adjusted"] * r["days"] for r in rows) / days
    lines = [
        "## Part 2: adjusting the CAMS model where there are no sensors",
        "",
        "CAMS reads well below the ground in Pakistan's smog. Cities without sensors get CAMS "
        "× the ratio (sum of ground truth ÷ sum of CAMS) over the last 30 days in all other "
        "cities. Test: hide each sensor city's own data, adjust its CAMS with the other "
        "cities' ratio, and compare with its real daily truth.",
        "",
        f"**All cities (day-weighted): MAE {raw:.1f} → {adj:.1f} µg/m³ "
        f"({(adj - raw) / raw:+.0%}).**",
        "",
        "| City | Days | MAE raw CAMS | MAE adjusted | Better? |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        better = "yes" if r["mae_adjusted"] < r["mae_raw"] else "**no**"
        lines.append(
            f"| {r['city']} | {r['days']} | {r['mae_raw']:.1f} | "
            f"{r['mae_adjusted']:.1f} | {better} |"
        )
    lines += [
        "",
        "**Limits.** The ratio is learned mostly from Punjab and Islamabad. Where a city's "
        "air behaves differently (mountains, desert) the adjustment can be worse than raw "
        "CAMS: see the rows marked **no**. The dashboard always says which source a value "
        "comes from.",
        "",
    ]
    return "\n".join(lines)


def _connect():
    import duckdb

    con = duckdb.connect(str(get_settings().data_dir / "warehouse.duckdb"), read_only=True)
    con.execute("SET TimeZone = 'UTC'")
    return con


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["fit", "evaluate"])
    args = parser.parse_args(argv)
    with _connect() as con:
        if args.action == "fit":
            results = fit(con)
            write_seed(results)
            REPORT.write_text(report_part1(results), encoding="utf-8")
        else:
            part1 = REPORT.read_text(encoding="utf-8").split("## Part 2", 1)[0]
            REPORT.write_text(part1 + report_part2(evaluate_cams_adjustment(con)), encoding="utf-8")
    log.info("Wrote %s", REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
