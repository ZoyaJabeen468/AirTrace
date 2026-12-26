"""P0.3 step 3: forecast accuracy by input quality (evaluation only).

    python -m airtrace.forecast.quality          # print the summary from the warehouse

Answers "are our forecasts worse when the sensor truth they were made from was old,
incomplete or missing?" It never changes a forecast; it only scores the ones we have.

Two sets, never mixed:

* backtest  the walk-forward backtest (data/forecast/backtest). It has no recorded inputs, so
            its input state is RECONSTRUCTED with the same function the live forecasts use
            (forecast/predict.provenance) on today's rebuilt warehouse. Late sensor data,
            calibration changes and ERA5 replacing forecast weather mean this is not an exact
            point-in-time record (provenance = "reconstructed").
* live      forecasts as they were issued (data/forecast/issued, append-only). Their input
            state is the one RECORDED when they were issued (P0.3 step 1); versions issued
            before that have none ("not_recorded"), and are never reclassified from today's
            data. Live forecasts issued from 21 Dec 2026 (after the input states existed)
            are also scored on their own as the prospective period: nothing in the rules was
            tuned on them.

Each live issue day can have several versions (two runs a day, re-runs). Two views, each
counting one version per model, city, issue day and lead day:

* first     the first version issued: what readers saw first
* latest    the last version issued (the existing scorecard's choice)
Only versions issued before the target day ENDED (24:00 Pakistan time) are eligible. Lead
day 1 is usually issued during its own target day (the issue day is the last complete day,
so the morning run forecasts "today"); hours_into_target_day records how far (negative =
issued before the target day began). The backtest has one version: view "only".

Persistence ("the last qualifying sensor day stays the same") uses only what was known
when the forecast was made: the forecast's own truth_latest_date (recorded or
reconstructed); for live versions without a record, the newest truth day that had ENDED
when the version was issued. Its value comes from today's truth table (revisions are
possible: see docs). Every model is compared with persistence on exactly the same rows:
the target day must have qualifying truth and the persistence value must exist.

Metrics (µg/m³ PM2.5, daily mean): MAE (typical miss, lower is better), RMSE (punishes big
misses), bias (mean of forecast minus observed: positive = too high), category agreement
(% of days whose EPA level matches the observed one), skill vs persistence = 100 x (1 -
MAE / persistence MAE): positive = better than persistence, negative = worse. Its 95 %
range is a week-block bootstrap (whole weeks resampled, because days in a week are not
independent). Evidence labels are fixed in advance (MIN_FORECASTS, MIN_WEEKS):
insufficient, better_than_persistence (range above 0), worse_than_persistence (range below
0), no_clear_difference (range includes 0).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from airtrace.common.logging import get_logger
from airtrace.forecast.backtest import TEST_PERIOD_FROM
from airtrace.forecast.predict import PROVENANCE_COLUMNS
from airtrace.forecast.predict import provenance as issue_provenance
from airtrace.publish.daily_alerts import LEVELS, input_state

log = get_logger("forecast.quality")

OUR_MODELS = ("combined", "lightgbm", "lstm")
BASE_MODEL = "lightgbm"  # issued in every live version: CAMS is scored on its rows
PROSPECTIVE_FROM = TEST_PERIOD_FROM  # issue day; its first version has no record yet
PKT = pd.Timedelta(hours=5)
MIN_FORECASTS = 50  # fewer scored forecasts than this: "insufficient"
MIN_WEEKS = 4  # fewer distinct issue weeks than this: "insufficient"
BOOT_REPS = 2000
SEED = 20261222
GROUPINGS = (
    "all",
    "input_status",  # the pipeline's own status (stale = truth older than the day before)
    "display_state",  # the website's rule (dated = truth 2 days old, stale = older)
    "issue_day_truth",  # did the issue day itself have qualifying truth?
    "truth_age",
    "issue_truth_hours",
    "weather_source",
)
_LOWER = np.array([lv[0] for lv in LEVELS])


# ---------------------------------------------------------------- groups


def truth_age_bucket(age) -> str:
    if age is None or pd.isna(age):
        return "unknown"
    age = int(age)
    return str(age) if age <= 2 else ("3-7" if age <= 7 else "8+")


def hours_bucket(hours) -> str:
    if hours is None or pd.isna(hours):
        return "unknown"
    h = int(hours)
    return "0" if h == 0 else "1-17" if h < 18 else "18-23" if h < 24 else "24"


def add_groups(rows: pd.DataFrame) -> pd.DataFrame:
    """Group labels of each scored row. not_recorded stays not_recorded everywhere."""
    out = rows.copy()
    status = out["input_day_status"].fillna("not_recorded")
    out["input_status"] = status
    out["display_state"] = [
        input_state(s, a) for s, a in zip(status, out["truth_age_days"], strict=True)
    ]
    out["truth_age"] = [
        "unknown" if s == "not_recorded" else truth_age_bucket(a)
        for s, a in zip(status, out["truth_age_days"], strict=True)
    ]
    age = pd.to_numeric(out["truth_age_days"], errors="coerce").astype(float)
    out["issue_day_truth"] = np.select(
        [status.eq("not_recorded").to_numpy(), (age == 0).to_numpy(), (age >= 1).to_numpy()],
        ["unknown", "own truth on issue day", "no qualifying truth on issue day"],
        default="no qualifying truth at all",
    )
    out["issue_truth_hours"] = [
        "unknown" if s == "not_recorded" else hours_bucket(h)
        for s, h in zip(status, out["truth_hours_on_issue_day"], strict=True)
    ]
    out["weather_source"] = out["weather_source"].fillna(
        pd.Series(np.where(status.eq("not_recorded"), "unknown", "none"), index=out.index)
    )
    out["all"] = "all"
    return out


# ---------------------------------------------------------------- live versions


def live_versions(issued: pd.DataFrame) -> pd.DataFrame:
    """One row per view (first, latest), model, city, issue day and lead day, with the
    version's own issue time and recorded inputs (missing columns: not recorded)."""
    f = issued.copy()
    for col in PROVENANCE_COLUMNS:
        if col not in f.columns:
            f[col] = pd.NA
    f["issue_date"] = pd.to_datetime(f["issue_date"])
    f["target_date"] = pd.to_datetime(f["target_date"])
    f["issued_at_utc"] = pd.to_datetime(f["issued_at_utc"])
    # hours since the target day began (00:00 Pakistan time); it ends after 24 hours
    f["hours_into_target_day"] = (
        (f["issued_at_utc"] + PKT - f["target_date"]) / pd.Timedelta(hours=1)
    ).round(1)
    f = f[f["hours_into_target_day"] < 24].copy()
    key = ["model", "city_code", "issue_date", "lead_day"]
    f = f.sort_values([*key, "issued_at_utc"])
    f["versions"] = f.groupby(key)["issued_at_utc"].transform("size")
    first = f.drop_duplicates(key, keep="first").assign(view="first")
    latest = f.drop_duplicates(key, keep="last").assign(view="latest")
    out = pd.concat([first, latest], ignore_index=True)
    out["provenance"] = np.where(out["input_day_status"].isna(), "not_recorded", "recorded")
    out["forecast_set"] = "live"
    return out


# ---------------------------------------------------------------- backtest inputs


def backtest_inputs(
    features: pd.DataFrame,
    issues: pd.DataFrame,
    truth_hours: pd.DataFrame | None,
    weather: pd.DataFrame | None,
) -> pd.DataFrame:
    """Reconstructed input state of each backtest (city, issue day), with predict.provenance.
    A backtest forecast is treated as made the next morning (the issue day is over)."""

    def on(frame, day, col):
        if frame is None:
            return None  # table unknown: stays empty, like predict.py
        return frame[frame["local_date"] == day].set_index("city_code")[col]

    parts = []
    for issue, g in issues.groupby("issue_date"):
        issue = pd.Timestamp(issue)
        made = issue + pd.Timedelta(days=1, hours=3, minutes=15)  # 08:15 PKT the next day
        cities = sorted(g["city_code"].unique())
        hours, prods = on(truth_hours, issue, "hours"), on(weather, issue, "products")
        p = issue_provenance(features, issue, made, cities, hours, prods)
        parts.append(p.assign(issue_date=issue))
    if not parts:
        return pd.DataFrame(columns=["city_code", "issue_date", *PROVENANCE_COLUMNS])
    return pd.concat(parts, ignore_index=True)


# ---------------------------------------------------------------- persistence and scoring


def persistence(rows: pd.DataFrame, truth: pd.DataFrame) -> pd.DataFrame:
    """Add persistence_date / persistence_pm25: the newest qualifying truth known when the
    forecast was made. Recorded or reconstructed rows use their truth_latest_date; live rows
    without a record use the newest truth day that had ended at issued_at_utc."""
    out = rows.copy()
    t = truth[["city_code", "local_date", "truth_pm25"]].dropna()
    t = t.assign(local_date=pd.to_datetime(t["local_date"]))
    known = pd.to_datetime(out["truth_latest_date"])
    unrecorded = out["provenance"].eq("not_recorded")
    if unrecorded.any():
        u = out.loc[unrecorded, ["city_code", "issue_date", "issued_at_utc"]].copy()
        ended = (pd.to_datetime(u["issued_at_utc"]) + PKT).dt.normalize() - pd.Timedelta(days=1)
        u["cutoff"] = np.minimum(ended.to_numpy(), pd.to_datetime(u["issue_date"]).to_numpy())
        u["_i"] = u.index
        days = t.assign(cutoff=t["local_date"])[["city_code", "cutoff", "local_date"]]
        # newest truth day on or before the cutoff, per city
        m = pd.merge_asof(
            u.sort_values("cutoff"), days.sort_values("cutoff"),
            on="cutoff", by="city_code", direction="backward",
        ).set_index("_i")  # fmt: skip
        known = known.copy()
        known.loc[m.index] = m["local_date"]
    out["persistence_date"] = known
    out = out.merge(
        t.rename(columns={"local_date": "persistence_date", "truth_pm25": "persistence_pm25"}),
        on=["city_code", "persistence_date"], how="left",
    )  # fmt: skip
    out["persistence_age_days"] = (out["issue_date"] - out["persistence_date"]).dt.days
    return out


def score(rows: pd.DataFrame, truth: pd.DataFrame, cams: pd.DataFrame | None) -> pd.DataFrame:
    """Row-level table: one row per scored forecast, with observed, persistence and (live)
    raw CAMS for the same city, issue day and target day."""
    t = truth[["city_code", "local_date", "truth_pm25"]].dropna()
    t = t.assign(local_date=pd.to_datetime(t["local_date"]))
    out = rows.merge(
        t.rename(columns={"local_date": "target_date", "truth_pm25": "observed_pm25"}),
        on=["city_code", "target_date"], how="inner",
    )  # fmt: skip
    out = persistence(out, truth)
    if cams is not None and len(cams):
        c = cams.assign(
            issue_date=pd.to_datetime(cams["issue_date"]),
            target_date=pd.to_datetime(cams["target_date"]),
        )[["city_code", "issue_date", "target_date", "predicted_pm25"]]
        out = out.merge(
            c.rename(columns={"predicted_pm25": "cams_pm25"}),
            on=["city_code", "issue_date", "target_date"], how="left",
        )  # fmt: skip
    else:
        out["cams_pm25"] = np.nan
    out["week"] = out["issue_date"] - pd.to_timedelta(out["issue_date"].dt.day_of_week, unit="D")
    return add_groups(out)


# ---------------------------------------------------------------- summary


def level(pm: np.ndarray) -> np.ndarray:
    return np.searchsorted(_LOWER, np.clip(pm, 0, None), side="right") - 1


def week_block_ranges(weeks, err_m, err_p, reps=BOOT_REPS, seed=SEED) -> dict:
    """95 % ranges of skill vs persistence and of the model's bias, resampling whole issue
    weeks (days in one week share weather, so they are not independent)."""
    _, idx = np.unique(weeks, return_inverse=True)
    sm, sp = np.bincount(idx, np.abs(err_m)), np.bincount(idx, np.abs(err_p))
    se, n = np.bincount(idx, err_m), np.bincount(idx).astype(float)
    k = len(sm)
    draw = np.random.default_rng(seed).integers(0, k, size=(reps, k))
    den = sp[draw].sum(axis=1)
    skill = 100 * (1 - sm[draw].sum(axis=1) / np.where(den > 0, den, np.nan))
    bias = se[draw].sum(axis=1) / n[draw].sum(axis=1)
    lo, hi = np.nanpercentile(skill, [2.5, 97.5])
    blo, bhi = np.percentile(bias, [2.5, 97.5])
    return {"skill": (float(lo), float(hi)), "bias": (float(blo), float(bhi))}


def evidence(n: int, weeks: int, lo: float | None, hi: float | None) -> str:
    if n < MIN_FORECASTS or weeks < MIN_WEEKS or lo is None:
        return "insufficient"
    if lo > 0:
        return "better_than_persistence"
    if hi < 0:
        return "worse_than_persistence"
    return "no_clear_difference"


def metrics(pred, obs, pers, weeks) -> dict:
    e, ep = pred - obs, pers - obs
    n, nw = len(e), len(np.unique(weeks))
    mae, pmae = np.abs(e).mean(), np.abs(ep).mean()
    r = week_block_ranges(weeks, e, ep) if n >= MIN_FORECASTS and nw >= MIN_WEEKS else None

    def rnd(v):
        return None if r is None else round(v, 1)

    return {
        "forecasts": n,
        "weeks": nw,
        "mae": round(mae, 1),
        "rmse": round(float(np.sqrt((e**2).mean())), 1),
        "bias": round(e.mean(), 1),
        "bias_range_low": rnd(r["bias"][0]) if r else None,
        "bias_range_high": rnd(r["bias"][1]) if r else None,
        "category_agreement_pct": round(100 * (level(pred) == level(obs)).mean(), 1),
        "persistence_mae": round(pmae, 1),
        "persistence_rmse": round(float(np.sqrt((ep**2).mean())), 1),
        "persistence_bias": round(ep.mean(), 1),
        "persistence_category_agreement_pct": round(100 * (level(pers) == level(obs)).mean(), 1),
        "skill_vs_persistence_pct": round(100 * (1 - mae / pmae), 1) if pmae > 0 else None,
        "skill_range_low": rnd(r["skill"][0]) if r else None,
        "skill_range_high": rnd(r["skill"][1]) if r else None,
        "evidence": evidence(n, nw, *(r["skill"] if r else (None, None))),
    }


def model_rows(g: pd.DataFrame, model: str) -> tuple[pd.DataFrame, pd.Series]:
    """One model's scored rows and its values, only where persistence exists too. Raw CAMS is
    scored on our own forecasts' rows."""
    src = g[g["model"] == (BASE_MODEL if model == "cams" else model)]
    pred = src["cams_pm25"] if model == "cams" else src["predicted_pm25"]
    ok = pred.notna() & src["persistence_pm25"].notna()
    return src[ok], pred[ok]


def row_metrics(s: pd.DataFrame, pred: pd.Series) -> dict:
    return metrics(
        pred.to_numpy(float),
        s["observed_pm25"].to_numpy(float),
        s["persistence_pm25"].to_numpy(float),
        s["week"].to_numpy(),
    )


def typed(rows: list[dict]) -> pd.DataFrame:
    """None (no range) -> NaN, so the columns are numbers in Parquet."""
    df = pd.DataFrame(rows)
    num = [c for c in df.columns if c.endswith(("_low", "_high", "_pct", "mae", "rmse", "bias"))]
    return df.astype({c: float for c in num})


def city_skill(scored: pd.DataFrame) -> pd.DataFrame:
    """P0.3 step 4: does each city's forecast beat persistence? One row per set, view, city,
    model and lead day, with the same metrics, range and evidence rule as `summarise`. Lead
    days are never pooled. `months` = calendar months (1-12) with a scored forecast: a city
    judged on few months is judged on those months only. `without_own_truth` = forecasts made
    without qualifying truth on their issue day (reconstructed or recorded; not-recorded ones
    are not counted)."""
    out = []
    if scored.empty:
        return pd.DataFrame()
    keys = ["forecast_set", "view", "city_code", "lead_day"]
    for (fset, view, city, lead), g in scored.groupby(keys):
        for model in (*OUR_MODELS, "cams"):
            s, pred = model_rows(g, model)
            if s.empty:
                continue
            row = {
                "forecast_set": fset,
                "view": view,
                "city_code": city,
                "model": model,
                "lead_day": int(lead),
                "first_issue_date": s["issue_date"].min().date(),
                "last_issue_date": s["issue_date"].max().date(),
                "months": s["issue_date"].dt.month.nunique(),
                "without_own_truth": int(
                    s["issue_day_truth"].str.startswith("no qualifying truth").sum()
                ),
            }
            out.append(row | row_metrics(s, pred))
    return typed(out)


def summarise(scored: pd.DataFrame) -> pd.DataFrame:
    """One row per set, period, view, grouping, group, model and lead day (0 = both)."""
    out = []
    periods = [("all", scored)]
    live = scored["forecast_set"].eq("live")
    periods.append(("prospective", scored[live & scored["issue_date"].ge(PROSPECTIVE_FROM)]))
    for period, data in periods:
        for (fset, view), d in data.groupby(["forecast_set", "view"]):
            for grouping in GROUPINGS:
                pooled = d.assign(lead_day=0)  # lead_day 0 = days 1 and 2 together
                for (group, lead), g in pd.concat([d, pooled]).groupby([grouping, "lead_day"]):
                    for model in (*OUR_MODELS, "cams"):
                        s, pred = model_rows(g, model)
                        if s.empty:
                            continue
                        row = {
                            "forecast_set": fset, "period": period, "view": view,
                            "grouping": grouping, "group": group, "model": model,
                            "lead_day": int(lead),
                            "provenance": "/".join(sorted(s["provenance"].unique())),
                            "issue_dates": s["issue_date"].nunique(),
                            "cities": s["city_code"].nunique(),
                        }  # fmt: skip
                        out.append(row | row_metrics(s, pred))
    return typed(out)


def matched_comparison(scored: pd.DataFrame, model="combined", exclude=(), reps=BOOT_REPS) -> dict:
    """Backtest error without the issue day's own truth, against forecasts WITH it for the same
    city, month and lead day. Gaps cluster in some cities and seasons (Sukkur in winter), so the
    plain group averages also compare harder places with easier ones; this removes that part.
    `ratio` 1.2 = misses 20 % larger. The range resamples whole weeks of the gap forecasts and
    takes the matched averages as given, so it is approximate."""
    b = scored[(scored["forecast_set"] == "backtest") & (scored["model"] == model)]
    b = b[~b["city_code"].isin(exclude) & b["persistence_pm25"].notna()].copy()
    b["miss"] = (b["predicted_pm25"] - b["observed_pm25"]).abs()
    b["month"] = b["issue_date"].dt.to_period("M")
    key = ["city_code", "month", "lead_day"]
    own = b["issue_day_truth"].eq("own truth on issue day")
    ref = b[own].groupby(key)["miss"].mean().rename("matched")
    g = b[~own].join(ref, on=key).dropna(subset=["matched"])
    if g.empty:
        return {"forecasts": 0}
    _, i = np.unique(g["week"], return_inverse=True)
    k = i.max() + 1
    draw = np.random.default_rng(SEED).multinomial(k, np.ones(k) / k, size=reps)
    r = (draw @ np.bincount(i, g["miss"])) / (draw @ np.bincount(i, g["matched"]))
    lo, hi = np.nanpercentile(r, [2.5, 97.5])
    return {
        "forecasts": len(g),
        "mae": round(g["miss"].mean(), 1),
        "matched_mae": round(g["matched"].mean(), 1),
        "ratio": round(g["miss"].mean() / g["matched"].mean(), 2),
        "range": (round(float(lo), 2), round(float(hi), 2)),
    }


# ---------------------------------------------------------------- from the warehouse


def read_inputs(con, data: Path) -> dict:
    """Everything the evaluation needs, from the DuckDB warehouse and the forecast files.
    The connection must use UTC (open_data._con does)."""
    local = "cast(ts_utc + interval 5 hour as date)"
    q = con.sql
    out = {
        "truth": q(
            "select city_code, local_date, truth_pm25 "
            "from airtrace_intermediate.int_city_truth_daily"
        ).df(),  # fmt: skip
        "features": q(
            "select city_code, local_date, truth_pm25, cams_hours "
            "from airtrace_gold.fct_forecast_features"
        ).df(),  # fmt: skip
        "truth_hours": q(
            f"select city_code, {local} as local_date, count(*) as hours "
            "from airtrace_gold.fct_source_comparison_hourly "
            "where best_truth_pm25 is not null group by 1, 2"
        ).df(),  # fmt: skip
        "weather": q(
            f"select city_code, {local} as local_date, string_agg(distinct "
            "weather_product, ',' order by weather_product) as products "
            "from airtrace_staging.stg_weather_hourly where not weather_is_missing "
            "and weather_product is not null group by 1, 2"
        ).df(),  # fmt: skip
        "cams": q(
            "select city_code, issue_date, target_date, lead_day, predicted_pm25 "
            "from airtrace_intermediate.int_cams_forecast_daily"
        ).df(),  # fmt: skip
    }
    for k in ("truth", "features", "truth_hours", "weather"):
        out[k]["local_date"] = pd.to_datetime(out[k]["local_date"])
    bt = sorted((data / "forecast" / "backtest").glob("*.parquet"))
    out["backtest"] = pd.concat([pd.read_parquet(p) for p in bt]) if bt else None
    out["issued"] = None
    if any((data / "forecast" / "issued").rglob("*.parquet")):
        glob = f"{data.as_posix()}/forecast/issued/**/*.parquet"
        out["issued"] = q(f"select * from read_parquet('{glob}', union_by_name = true)").df()
    return out


def build(inputs: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(scored rows, summary) for the backtest and the live forecasts."""
    parts = []
    bt = inputs.get("backtest")
    if bt is not None and len(bt):
        bt = bt.assign(
            issue_date=pd.to_datetime(bt["issue_date"]),
            target_date=pd.to_datetime(bt["target_date"]),
        )
        prov = backtest_inputs(
            inputs["features"], bt[["city_code", "issue_date"]].drop_duplicates(),
            inputs.get("truth_hours"), inputs.get("weather"),
        )  # fmt: skip
        b = bt.drop(columns=[c for c in PROVENANCE_COLUMNS if c in bt.columns]).merge(
            prov, on=["city_code", "issue_date"], how="left"
        )
        b = b.assign(
            truth_latest_date=pd.to_datetime(b["truth_latest_date"]),
            forecast_set="backtest", view="only", provenance="reconstructed",
            issued_at_utc=pd.NaT, versions=1,
        )  # fmt: skip
        parts.append(score(b, inputs["truth"], None))
    if inputs.get("issued") is not None and len(inputs["issued"]):
        v = live_versions(inputs["issued"])
        v["truth_latest_date"] = pd.to_datetime(v["truth_latest_date"])
        parts.append(score(v, inputs["truth"], inputs.get("cams")))
    if not parts:
        return pd.DataFrame(), pd.DataFrame()
    cols = ["forecast_set", "view", "provenance", "model", "city_code", "issue_date",
            "target_date", "lead_day", "issued_at_utc", "hours_into_target_day", "versions",
            "predicted_pm25",
            "observed_pm25", "persistence_date", "persistence_age_days", "persistence_pm25",
            "cams_pm25", *PROVENANCE_COLUMNS, "input_status", "display_state",
            "issue_day_truth", "truth_age", "issue_truth_hours", "all", "week"]  # fmt: skip
    scored = pd.concat([p[[c for c in cols if c in p.columns]] for p in parts], ignore_index=True)
    return scored, summarise(scored)


def main() -> int:
    import duckdb

    from airtrace.common.config import get_settings

    s = get_settings()
    with duckdb.connect(str(s.data_dir / "warehouse.duckdb"), read_only=True) as con:
        con.execute("SET TimeZone = 'UTC'")
        scored, summary = build(read_inputs(con, s.data_dir))
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    keep = ["forecast_set", "period", "view", "grouping", "group", "model", "lead_day",
            "forecasts", "weeks", "mae", "persistence_mae", "skill_vs_persistence_pct",
            "skill_range_low", "skill_range_high", "evidence"]  # fmt: skip
    print(summary[summary["model"].isin(["combined", "lightgbm"])][keep].to_string(index=False))
    print("\nNo own truth vs same city, month and lead day:", matched_comparison(scored))
    print("... without Sukkur:", matched_comparison(scored, exclude=("SKZ",)))
    log.info("%d scored forecasts, %d summary rows", len(scored), len(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
