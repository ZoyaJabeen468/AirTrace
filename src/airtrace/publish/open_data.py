"""Export the Gold layer as a documented open dataset (Module 9 FE-4).

    python -m airtrace.publish.open_data export        # -> data/open/ (files + README.md)
    python -m airtrace.publish.open_data push          # data/open/ -> HF_OPEN_REPO

* Every table is written as Parquet (fast, typed); the smaller ones also as CSV, which
  opens in Excel.
* README.md is a Hugging Face "dataset card": what each table is, every column with
  its type and description (taken from the dbt docs, so documentation is written once),
  sources and licences, and when the data was last refreshed.
* `push` replaces the files in the public repo in one commit. The repo itself is
  created only with --create (making data public is a deliberate decision).

The dashboard (dashboard/app.py) reads these same files, so the website and the
download are always identical.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from airtrace.common.config import PROJECT_ROOT, get_settings
from airtrace.common.logging import get_logger
from airtrace.publish import licensing

log = get_logger("open_data")

G = "airtrace_gold"
# file name -> (dbt model it comes from, SQL, also write CSV?)
TABLES: dict[str, tuple[str | None, str, bool]] = {
    "cities": ("dim_city", f"select * from {G}.dim_city order by city_code", True),
    "sensors": ("dim_sensor", f"select * from {G}.dim_sensor order by sensor_id", True),
    "city_daily": (
        "fct_city_daily",
        f"select * from {G}.fct_city_daily order by city_code, local_date",
        True,
    ),
    # P0-2: per city, how much is measured vs estimated, how fresh, how many sensors
    "city_status": (
        "fct_city_status",
        f"select * from {G}.fct_city_status order by city_code",
        True,
    ),
    "city_hourly": (
        "fct_city_hourly",
        f"select * from {G}.fct_city_hourly order by city_code, ts_utc",
        False,
    ),
    "sensor_daily": (
        "fct_sensor_daily",
        # Fix 4: only providers whose licence allows republishing (see provider_licence)
        f"select d.* from {G}.fct_sensor_daily as d join {G}.dim_sensor as s using (sensor_id) "
        "where s.can_republish order by d.sensor_id, d.local_date",
        False,
    ),
    "upwind_smoke_daily": (
        "fct_upwind_smoke_daily",
        f"select * from {G}.fct_upwind_smoke_daily order by city_code, local_date",
        True,
    ),
    "smoke_vs_pm25": (
        "fct_smoke_vs_pm25",
        f"select * from {G}.fct_smoke_vs_pm25 order by city_code, season",
        True,
    ),
    "fire_attribution_daily": (
        "fct_fire_attribution_daily",
        f"select * from {G}.fct_fire_attribution_daily order by city_code, local_date",
        True,
    ),
    "attribution_vs_pm25": (
        "fct_attribution_vs_pm25",
        f"select * from {G}.fct_attribution_vs_pm25 order by city_code, season",
        True,
    ),
    "source_reliability": (
        "fct_source_reliability",
        f"select * from {G}.fct_source_reliability order by city_code, month, source_id",
        True,
    ),
    "source_comparison_hourly": (
        "fct_source_comparison_hourly",
        f"select * from {G}.fct_source_comparison_hourly order by city_code, ts_utc",
        False,
    ),
    "forecast_scorecard": (
        "fct_forecast_scorecard",
        f"select * from {G}.fct_forecast_scorecard "
        "order by forecast_set, model, city_code, season, lead_day",
        True,
    ),
    "forecast_scorecard_daily": (
        "fct_forecast_scorecard_daily",
        f"select * from {G}.fct_forecast_scorecard_daily "
        "order by forecast_set, model, city_code, issue_date, lead_day",
        True,
    ),
    # P0.3 step 3: forecast accuracy by input quality (built in Python by forecast/quality)
    "forecast_quality": (None, "", True),
    # P0.3 step 4: does each city's forecast beat persistence? (same module)
    "forecast_city_skill": (None, "", True),
    # P0.3 step 5: a range from past errors, shown only where it passed its check
    "forecast_ranges": (None, "", True),
    # the newest forecasts of every model (ours and CAMS) for the coming days
    "forecasts_latest": (
        None,
        """
        with ours as (
            select model, city_code, cast(issue_date as date) as issue_date,
                   cast(target_date as date) as target_date, lead_day, predicted_pm25,
                   cast(issued_at_utc as timestamp) as issued_at_utc, {provenance},
                   row_number() over (partition by model, city_code, lead_day
                                      order by issue_date desc, issued_at_utc desc) as rn
            from read_parquet('{data}/forecast/issued/**/*.parquet', union_by_name = true)
        ),
        cams as (
            select 'cams' as model, city_code, issue_date, target_date, lead_day,
                   predicted_pm25,
                   row_number() over (partition by city_code, target_date
                                      order by issue_date desc) as rn
            from airtrace_intermediate.int_cams_forecast_daily
            -- CAMS issues a day later than our models, so keep its newest forecast for
            -- every day from our oldest target onwards: then all models share target days
            where target_date >= (select min(target_date) from ours where rn = 1)
        )
        select model, city_code, issue_date, target_date, lead_day,
               round(predicted_pm25, 1) as predicted_pm25,
               issued_at_utc, truth_latest_date, truth_age_days, truth_hours_on_issue_day,
               cams_hours_on_issue_day, weather_source,
               -- P0.3: files issued before P0.3 did not record their inputs
               coalesce(input_day_status, 'not_recorded') as input_day_status
        from ours where rn = 1
        union all
        -- CAMS is not our model: our input provenance does not apply to it
        select model, city_code, issue_date, target_date, lead_day,
               round(predicted_pm25, 1),
               null, null, null, null, null, null, null
        from cams where rn = 1
        order by city_code, lead_day, model
        """,
        True,
    ),
    # alerts from the streaming test runs (Module 2), newest first
    "alerts_recent": (
        None,
        """
        select *
        from read_parquet('{data}/alerts/**/*.parquet', union_by_name = true)
        order by alert_created_at desc
        limit 500
        """,
        True,
    ),
    # fire detections of the last 14 days (for the hotspot map)
    "fires_recent": (
        "stg_fires",
        """
        select fire_id, acq_ts_utc, lat, lon, frp_mw, confidence, instrument, daynight
        from airtrace_staging.stg_fires
        where acq_ts_utc >= (select max(acq_ts_utc) from airtrace_staging.stg_fires)
                            - interval 14 day
        order by acq_ts_utc
        """,
        True,
    ),
}

# Published tables that are being retired: name -> (replacement, last day it is published).
# Users get a dated notice in the dataset card instead of a silent break.
DEPRECATED = {
    "fire_attribution_daily": ("upwind_smoke_daily", "2027-03-31"),
    "attribution_vs_pm25": ("smoke_vs_pm25", "2027-03-31"),
}

# What changed for users, newest first (shown in the dataset card).
CHANGELOG = [
    (
        "2026-12-24",
        "New `forecast_ranges`: for each city and lead day, the range that held about 8 in 10 "
        "past forecasts, given only where it passed a check on months it had not seen, with "
        "the check's results and the live results so far. No forecast changed.",
    ),
    (
        "2026-12-23",
        "New `forecast_city_skill`: for each city, model and lead day, whether the forecast "
        "beats persistence on the same rows, with a week-block bootstrap range and an evidence "
        "label (backtest and live apart). Evaluation only: no forecast changed.",
    ),
    (
        "2026-12-23",
        "New `forecast_quality`: forecast accuracy by input-data quality (fresh, partial, "
        "stale or not-recorded sensor truth), first-issued and latest-issued live forecasts "
        "kept apart, every model compared with persistence on the same rows, with week-block "
        "bootstrap ranges and an evidence label. Evaluation only: no forecast changed.",
    ),
    (
        "2026-12-23",
        "Alert provenance (P0.3). In `alerts_daily.json`, outlook rows and alert days that use "
        "our forecast gain `forecast_input_day_status`, `forecast_truth_latest_date`, "
        "`forecast_truth_age_days`, `forecast_issued_at_utc` and `forecast_input_note`, copied "
        "from the forecast that was used; new alert messages end with the same note when the "
        "forecast's inputs were stale, unavailable, partial or not recorded. Alert values, "
        "levels and rules are unchanged; older alerts are kept as they were sent.",
    ),
    (
        "2026-12-22",
        "Forecast input provenance (P0.3 step 1). `forecasts_latest` gains `issued_at_utc`, "
        "`truth_latest_date`, `truth_age_days`, `truth_hours_on_issue_day`, "
        "`cams_hours_on_issue_day`, `weather_source` and `input_day_status` (complete, "
        "partial, stale, unavailable; not_recorded for forecasts issued before this change). "
        "They describe what the models could see; forecast values are unchanged.",
    ),
    (
        "2026-12-21",
        "Disagreeing sensors and alert safeguard (P0-2b). `city_hourly` gains "
        "`sensor_agreement` (reference, consensus, agree, disagree, single, none); "
        "`city_daily` gains `sensor_check` (corroborated, sensors_disagree, uncorroborated, "
        "no_sensor), `hours_corroborated`, `hours_single_sensor`, `hours_sensors_disagree`, "
        "`cams_city_ratio`, `cams_national_ratio`. Two sensors disagree when one reads more "
        "than 2x the other and more than 30 ug/m3 apart. The smog alerts' CAMS multiplier now "
        "uses only sensor-checked or fully estimated days, and `alerts_daily.json` outlook "
        "rows show `multiplier`, `multiplier_basis` and `multiplier_sensor_days`.",
    ),
    (
        "2026-12-20",
        "Data provenance (P0-2). New `city_status` table (sensors active and reporting, "
        "last sensor reading, share of measured / calibrated / estimated hours over 7 days). "
        "`city_hourly` gains `pm25_provenance` (measured, calibrated, estimated, unavailable), "
        "`sensors_used`, `sensors_calibrated`; `city_daily` gains `pm25_provenance` (also "
        "`mixed`), `sensor_share`, `hours_sensors_limited`, `hours_calibrated`, "
        "`hours_estimated`, `completeness`. `pm25_best_source` has a new hourly value, "
        "`sensors_limited`: hours with 1-2 sensors now use those sensors instead of the model "
        "estimate (a leave-one-out test found one calibrated sensor about half as wrong as the "
        "estimate). Forecasts and reliability scores are still judged against 3+ sensors only.",
    ),
    (
        "2026-12-20",
        "New `alerts_daily.json` and `alerts.xml`: daily smog alerts in English and Urdu "
        "(see Smog alerts). `forecasts_latest` has a new model, `combined` (average of LightGBM "
        "and the LSTM), the forecast the website shows. Later the same day: every alert has a "
        "`code` and the file a `summary_code`, so people can check a message is genuine.",
    ),
    (
        "2026-12-16",
        "New `upwind_smoke_daily` and `smoke_vs_pm25` replace `fire_attribution_daily` and "
        "`attribution_vs_pm25`: the score is renamed *upwind smoke risk* (it indicates smoke "
        "that could reach a city, it does not prove cause), bands are None / Low / Elevated / "
        "High / Very high, and PM2.5 is the best estimate. The old tables stay, unchanged, "
        "until 2027-03-31.",
    ),
    (
        "2026-12-16",
        "Best-estimate PM2.5: `city_daily` gains `pm25_best_mean`, `pm25_best_source`, "
        "`pm25_best_category`, `hours_ground`; `city_hourly` gains `pm25_best`, "
        "`pm25_best_source`. Low-cost sensor values are now calibrated. Existing columns keep "
        "their meaning (`pm25_mean` is still the CAMS model).",
    ),
]

# P0.3: input provenance of our forecasts (see airtrace.forecast.predict). Files issued
# before P0.3 lack these columns, so the export fills them with typed NULLs.
FORECAST_PROVENANCE = {
    "truth_latest_date": "date",
    "truth_age_days": "bigint",
    "truth_hours_on_issue_day": "bigint",
    "cams_hours_on_issue_day": "bigint",
    "weather_source": "varchar",
    "input_day_status": "varchar",
}


def provenance_select(con, data: Path) -> str:
    """Select list for the provenance columns: the column where any issued file has it,
    else a typed NULL (older files never recorded it)."""
    glob = f"{data.as_posix()}/forecast/issued/**/*.parquet"
    present = set(
        con.sql(f"select * from read_parquet('{glob}', union_by_name = true) limit 0").columns
    )
    return ", ".join(
        f"cast({c} as {t}) as {c}" if c in present else f"cast(null as {t}) as {c}"
        for c, t in FORECAST_PROVENANCE.items()
    )


EXTRA_DOCS = {
    "forecasts_latest": "The newest forecast of each model (combined = average of "
    "LightGBM and LSTM, the one the website shows; LightGBM; LSTM; CAMS) per city "
    "and target day (lead_day 1 = issued the day before), daily mean PM2.5 in µg/m³. "
    "Input provenance of our models (P0.3; empty for CAMS): `issued_at_utc` when the "
    "forecast was made; `truth_latest_date` newest day with sensor truth (official monitor "
    "or 3+ sensors, 18+ hours) on or before the issue day and `truth_age_days` its age; "
    "`truth_hours_on_issue_day` and `cams_hours_on_issue_day` hours available for the issue "
    "day; `weather_source` (era5, forecast_model, mixed); `input_day_status`: complete, "
    "partial (day not over, or no own truth, or missing CAMS hours), stale (truth older "
    "than the day before), unavailable (no truth or no CAMS), or not_recorded (issued "
    "before P0.3: unknown, not missing).",
    "forecast_quality": "Forecast accuracy by input-data quality (P0.3 step 3; evaluation "
    "only, no forecast is changed). One row per `forecast_set` (backtest = walk-forward test "
    "on days before 21 Dec 2026, "
    "its input state RECONSTRUCTED from today's rebuilt data; live = issued forecasts, input "
    "state as RECORDED, or `not_recorded` for older versions), `period` (all; prospective = "
    "live forecasts issued from 21 Dec 2026), `view` (backtest: only; live: first = first "
    "version issued, latest = last version issued before the target day ended), `grouping` "
    "and `group` (input_status, display_state = the website's rule, issue_day_truth, "
    "truth_age, issue_truth_hours, weather_source), `model` (cams = raw CAMS on the same rows, "
    "live only) and `lead_day` (0 = days 1 and 2 together). Persistence = the last qualifying "
    "sensor day known when the forecast was made, scored on exactly the same rows. `mae`, "
    "`rmse` µg/m³; `bias` mean of forecast minus observed (negative = too low); "
    "`category_agreement_pct` % of days in the same EPA level as observed; "
    "`skill_vs_persistence_pct` 100 x (1 - MAE / persistence MAE), with a 95 % week-block "
    "bootstrap range (`skill_range_low/high`, also `bias_range_low/high`). `evidence`: "
    "insufficient (under 50 forecasts or 4 weeks: no range), better_than_persistence or "
    "worse_than_persistence (range excludes 0), no_clear_difference (range includes 0).",
    "forecast_city_skill": "Does each city's forecast beat persistence? (P0.3 step 4; "
    "evaluation only.) One row per `forecast_set`, `view`, `city_code`, `model` and `lead_day` "
    "(1 or 2, never pooled), with the metrics, ranges and `evidence` rule of "
    "`forecast_quality`. `months` = calendar months with a scored forecast (a city with few is "
    "judged on those only); `without_own_truth` = forecasts made without qualifying sensor "
    "truth on their issue day. Cities without sensor truth are not scored. Backtest results "
    "rest almost entirely on days with fresh sensor data.",
    "forecast_ranges": "A range from past errors for our published forecast (P0.3 step 5). "
    "Range = `predicted_pm25` x `low_ratio` to x `high_ratio` (10th and 90th percentile of "
    "observed / forecast in the backtest up to `learned_until`); for forecasts with "
    "`input_day_status` = complete only. A description of past errors, not a probability. "
    "`status`: shown; failed_check (fewer than 75 % or more than 90 % of held-out values "
    "inside, or fewer than 70 % in October to December); too_few (under 50 forecasts or 4 "
    "weeks); failed_live (under 70 % of at least 50 live forecasts). Ratios are empty unless "
    "shown. `tested_*` = months from July 2026, each judged by earlier data only; `oct_dec_*` "
    "= its October to December part; `live_*` = real forecasts from 21 Dec 2026.",
    "alerts_recent": "Alerts from the streaming pipeline's test runs (Kafka + Spark, "
    "Module 2), newest first. These runs mix live readings with simulated street sensors; "
    "`is_simulated_smog` marks the city given a simulated smog episode.",
    "fires_recent": "Satellite fire detections (NASA FIRMS, VIIRS + MODIS) of the last 14 days.",
}

LICENCE_NOTE = (Path(__file__).parent / "licences.md").read_text(encoding="utf-8")


def _con(data: Path):
    import duckdb

    con = duckdb.connect(str(data / "warehouse.duckdb"), read_only=True)
    con.execute("SET TimeZone = 'UTC'")  # local dates are computed in UTC+5 by dbt
    return con


def export(data: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*"):
        if old.is_file():
            old.unlink()
    meta = {"refreshed_at_utc": datetime.now(UTC).isoformat(timespec="seconds"), "tables": {}}
    evaluated = None
    with _con(data) as con:
        for name, (_, sql, csv) in TABLES.items():
            needs = {
                "forecasts_latest": "forecast/issued",
                "alerts_recent": "alerts",
                "forecast_quality": "forecast",
                "forecast_city_skill": "forecast",
                "forecast_ranges": "forecast",
            }
            if name in needs and not any((data / needs[name]).rglob("*.parquet")):
                log.warning("No files in %s yet: skipping %s", data / needs[name], name)
                continue
            extra = {}
            if name == "forecasts_latest":
                extra["provenance"] = provenance_select(con, data)
            if name in ("forecast_quality", "forecast_city_skill", "forecast_ranges"):
                from airtrace.forecast import quality, ranges

                if evaluated is None:  # these tables come from one scoring
                    scored, summary = quality.build(quality.read_inputs(con, data))
                    evaluated = {
                        "forecast_quality": summary,
                        "forecast_city_skill": quality.city_skill(scored),
                        "forecast_ranges": ranges.forecast_ranges(scored),
                    }
                if evaluated[name].empty:
                    log.warning("No scored forecasts yet: skipping %s", name)
                    continue
                rel = con.from_df(evaluated[name])
            else:
                rel = con.sql(sql.format(data=data.as_posix(), **extra))
            rel.write_parquet(str(out / f"{name}.parquet"), compression="zstd")
            if csv:
                rel.write_csv(str(out / f"{name}.csv"))
            cols = [[c, str(t)] for c, t in zip(rel.columns, rel.types, strict=True)]
            path = (out / f"{name}.parquet").as_posix()
            rows = con.execute(f"select count(*) from read_parquet('{path}')").fetchall()[0][0]
            meta["tables"][name] = {"rows": rows, "columns": cols, "csv": csv}
            log.info("%-26s %10s rows", name, f"{rows:,}")
    (out / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def licence_gate() -> licensing.Observed | None:
    """Stop the export if a provider's licence changed since it was reviewed (Fix 4)."""
    status, obs = licensing.check()
    if status:
        raise SystemExit("A data provider's licence changed: export stopped (see errors above)")
    return obs


def dbt_docs(manifest_path: Path) -> dict[str, dict]:
    """Model and column descriptions from dbt's manifest.json, by model name."""
    if not manifest_path.exists():
        return {}
    nodes = json.loads(manifest_path.read_text(encoding="utf-8"))["nodes"]
    return {
        n["name"]: {
            "description": " ".join(n.get("description", "").split()),
            "columns": {
                c: " ".join(v.get("description", "").split()) for c, v in n["columns"].items()
            },
        }
        for n in nodes.values()
        if n["resource_type"] == "model"
    }


def _repo_name() -> str:
    import os

    return os.environ.get("HF_OPEN_REPO", "").strip() or "ZoyaJabeen/airtrace-open"


def dataset_card(meta: dict, docs: dict[str, dict], sensors=None) -> str:
    configs = "\n".join(
        f"  - config_name: {t}\n    data_files: {t}.parquet" for t in meta["tables"]
    )
    parts = [
        "---",
        "license: cc-by-4.0",
        "language: [en, ur]",
        "pretty_name: AirTrace Pakistan air quality",
        "tags: [air-quality, pm2.5, pakistan, smog, wildfires, forecasting]",
        "configs:",
        configs,
        "---",
        "",
        "# AirTrace: open air quality data for Pakistan",
        "",
        "Hourly and daily PM2.5 for 20 Pakistani cities with weather, satellite fires, "
        "ground-sensor reliability scores, wind-aware fire attribution and next-day "
        "forecasts. Rebuilt automatically twice a day by the "
        "[AirTrace pipeline](https://github.com/ZoyaJabeen468/AirTrace).",
        "",
        f"**Last refreshed:** {meta['refreshed_at_utc']} (UTC). "
        "Times are UTC (`ts_utc`); `local_date` is Pakistan time (UTC+5). "
        "PM2.5 is in µg/m³.",
        "",
        "## Quick start",
        "",
        "```python",
        "import pandas as pd",
        f"url = 'https://huggingface.co/datasets/{_repo_name()}/resolve/main/city_daily.parquet'",
        "df = pd.read_parquet(url)",
        "```",
        "",
        "Refreshed twice a day. Each month's first version is kept as a tag "
        "(`snapshot-YYYY-MM`); to pin one, use `/resolve/snapshot-2026-12/` in the URL. "
        "Older daily versions are not kept.",
        "",
        "## Tables",
        "",
        "| Table | Rows | Formats | What it is |",
        "|---|---|---|---|",
    ]
    for name, t in meta["tables"].items():
        model = TABLES[name][0]
        desc = EXTRA_DOCS.get(name) or docs.get(model or "", {}).get("description", "")
        if name in DEPRECATED:
            new, until = DEPRECATED[name]
            desc = f"**Deprecated: use `{new}`; published until {until}.** {desc}"
        fmts = "Parquet, CSV" if t["csv"] else "Parquet"
        parts.append(f"| `{name}` | {t['rows']:,} | {fmts} | {desc} |")
    parts += [
        "",
        "## Smog alerts",
        "",
        "`alerts_daily.json` (last 30 days, plus today's outlook per city) and `alerts.xml` "
        "(RSS): cities where the air is expected to be Unhealthy or worse today or tomorrow, "
        "with a message in English and Urdu. The same alerts go out as free phone "
        "notifications through [ntfy](https://ntfy.sh): subscribe to `airtrace-pk` "
        "(all cities) or a city topic such as `airtrace-pk-lahore`. "
        "Free ntfy topics accept posts from anyone, so every real alert carries a `code` "
        '(e.g. `LHE-2612200815`); check it on the site\'s "Get alerts" page, which looks it '
        "up in this file. A student project, not an official warning.",
    ]
    parts += ["", "## Changes", ""]
    parts += [f"- **{day}:** {text}" for day, text in CHANGELOG]
    parts += ["", "## Columns", ""]
    for name, t in meta["tables"].items():
        cols = docs.get(TABLES[name][0] or "", {}).get("columns", {})
        parts += [f"### `{name}`", "", "| Column | Type | Description |", "|---|---|---|"]
        parts += [f"| `{c}` | {typ} | {cols.get(c, '')} |" for c, typ in t["columns"]]
        parts.append("")
    parts.append(LICENCE_NOTE.replace("{year}", meta["refreshed_at_utc"][:4]))
    parts.append(licensing.credits_markdown(sensors))
    return "\n".join(parts)


def push(out: Path, repo: str, token: str, create: bool = False) -> None:
    from huggingface_hub import HfApi

    api = HfApi(token=token)
    if create:
        api.create_repo(repo, repo_type="dataset", private=False, exist_ok=True)
    commit = api.upload_folder(
        repo_id=repo,
        repo_type="dataset",
        folder_path=out,
        delete_patterns="**",  # one commit: old files out, new files in
        commit_message=f"Refresh {datetime.now(UTC):%Y-%m-%d %H:%M} UTC",
    )
    log.info("Published %s to https://huggingface.co/datasets/%s", out, repo)
    # Fix 5: the first publish of each month is tagged, so users can pin a version even
    # after the weekly history squash (a tag keeps its commit).
    tag = snapshot_tag(datetime.now(UTC))
    tags = {t.name for t in api.list_repo_refs(repo, repo_type="dataset").tags}
    if tag not in tags:
        api.create_tag(repo, tag=tag, revision=commit.oid, repo_type="dataset")
        log.info("Tagged this version as %s", tag)


def snapshot_tag(when: datetime) -> str:
    return f"snapshot-{when:%Y-%m}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["export", "push"])
    parser.add_argument("--create", action="store_true", help="create the public repo")
    args = parser.parse_args(argv)

    s = get_settings()
    out = s.data_dir / "open"
    if args.action == "export":
        observed = licence_gate()
        meta = export(s.data_dir, out)
        docs = dbt_docs(PROJECT_ROOT / "dbt" / "target" / "manifest.json")
        card = dataset_card(meta, docs, observed)
        (out / "README.md").write_text(card, encoding="utf-8")
        return 0
    import os

    repo = os.environ.get("HF_OPEN_REPO", "").strip()
    if not repo:
        log.warning("HF_OPEN_REPO is not set: nothing published")
        return 99  # Airflow treats exit code 99 as "skipped"
    push(out, repo, s.require("hf_token"), create=args.create)
    return 0


if __name__ == "__main__":
    sys.exit(main())
