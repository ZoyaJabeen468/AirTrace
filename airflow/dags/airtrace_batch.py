"""AirTrace batch pipeline (Module 8): every batch step, in order, as one Airflow DAG.

    check_keys -> collect_bronze -> pull_lake -> build_silver -> push_silver
                                                build_silver -> dbt_build_duckdb
    dbt_build_duckdb -> dbt_docs
    dbt_build_duckdb -> forecast_issue, forecast_backtest -> push_forecast
                        forecast_issue, forecast_backtest -> load_bigquery -> dbt_build_bigquery
                        forecast_issue, forecast_backtest -> export_open_data -> build_alerts
                        build_alerts -> publish_open_data -> send_alerts
    push_silver, push_forecast, publish_open_data -> compact_repos (Sundays)

* Each box is a task. An arrow means "only start after the previous task succeeded".
* Network steps retry automatically (APIs and the lake sometimes fail for a minute).
* dbt on DuckDB is a quality gate: if a data test fails, nothing is sent to BigQuery.
* No GCP key configured -> the BigQuery tasks are SKIPPED (exit code 99), not failed.
* The forecast backtest re-runs on Sundays only; other days it is skipped, and the
  tasks after it use the trigger rule "none_failed" so a skip doesn't stop them.

Airflow only orchestrates. The real work runs as `python -m airtrace...` commands in
the project's own environment (AIRTRACE_PYTHON), so Airflow's many pinned
dependencies never clash with Spark's and dbt's.

On GitHub Actions the DAG is run with `airflow dags test airtrace_batch`, twice a day
(see .github/workflows/pipeline.yml). In a Codespace the same file runs under the
full Airflow scheduler and web UI.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

REPO = os.environ.get("AIRTRACE_HOME", str(Path(__file__).resolve().parents[2]))
PY = os.environ.get("AIRTRACE_PYTHON", "python")


def step(task_id: str, command: str, **kwargs) -> BashOperator:
    """A task that runs one project command from the repository folder."""
    return BashOperator(
        task_id=task_id,
        bash_command=f"set -euo pipefail; {command}",
        cwd=REPO,
        **kwargs,
    )


default_args = {
    "owner": "airtrace",
    "retries": 1,  # one automatic retry for every task...
    "retry_delay": timedelta(minutes=1),
    "retry_exponential_backoff": True,  # ...waiting longer after each failure
    "execution_timeout": timedelta(minutes=30),
}

with DAG(
    dag_id="airtrace_batch",
    description="Bronze -> Silver -> Gold, twice a day",
    schedule="15 3,15 * * *",  # 08:15 and 20:15 Pakistan time (CAMS issues every 12 h)
    start_date=datetime(2026, 12, 1),
    catchup=False,  # never try to "make up" missed past runs
    max_active_runs=1,  # two runs must never write the lake at the same time
    default_args=default_args,
    tags=["airtrace", "batch"],
    doc_md=__doc__,
) as dag:
    # Fails only for a missing/rejected key; a source that is down is just a warning
    check_keys = step("check_keys", f"{PY} -m airtrace.check_keys")

    collect_bronze = step(
        "collect_bronze",
        f"{PY} -m airtrace.ingestion.run --storage hf --allow-partial",
        retries=2,  # public APIs: rate limits and timeouts are common
        retry_delay=timedelta(minutes=5),
        execution_timeout=timedelta(minutes=45),
    )

    pull_lake = step(
        "pull_lake",
        # Bronze to rebuild Silver; earlier forecasts so dbt can score them;
        # streaming alerts for the open dataset / dashboard
        f"{PY} -m airtrace.common.lake_sync pull bronze && "
        f"{PY} -m airtrace.common.lake_sync pull forecast && "
        f"{PY} -m airtrace.common.lake_sync pull alerts",
        retries=2,
    )

    build_silver = step(
        "build_silver",
        f"{PY} -m airtrace.silver.build",
        execution_timeout=timedelta(minutes=45),
    )

    push_silver = step("push_silver", f"{PY} -m airtrace.common.lake_sync push silver", retries=2)

    dbt_build_duckdb = step("dbt_build_duckdb", f"{PY} -m airtrace.warehouse.dbt_run build")

    dbt_docs = step(
        "dbt_docs", f"{PY} -m airtrace.warehouse.dbt_run docs generate --static", retries=0
    )

    # Module 7: issue tomorrow's and the day after's forecasts on every run ...
    forecast_issue = step("forecast_issue", f"{PY} -m airtrace.forecast.predict")

    # ... and re-test the models on the past (walk-forward backtest) once a week
    forecast_backtest = step(
        "forecast_backtest",
        'if [ "$(date -u +%u)" != "7" ] && [ -f data/forecast/backtest/predictions.parquet ]; '
        'then echo "The backtest runs on Sundays"; exit 99; fi; '
        f"{PY} -m airtrace.forecast.backtest",
        # Fix 7: the LSTM now trains 3 networks per month tested (~35 min locally)
        execution_timeout=timedelta(minutes=120),
    )

    push_forecast = step(
        "push_forecast",
        f"{PY} -m airtrace.common.lake_sync push forecast",
        retries=2,
        trigger_rule="none_failed",  # run even when the weekly backtest was skipped
    )

    load_bigquery = step(
        "load_bigquery",
        'if [ -z "${GCP_SA_KEYFILE:-}" ]; then echo "No GCP key: skipping BigQuery"; exit 99; fi; '
        f"{PY} -m airtrace.warehouse.load_bq",
        retries=2,
        trigger_rule="none_failed",
    )

    dbt_build_bigquery = step(
        "dbt_build_bigquery", f"{PY} -m airtrace.warehouse.dbt_run build --target prod"
    )

    # Module 9: export Gold as the open dataset (what the dashboard reads) and publish it.
    # Publishing is skipped (exit 99) until the HF_OPEN_REPO variable names a public repo.
    export_open_data = step(
        "export_open_data",
        f"{PY} -m airtrace.publish.open_data export",
        retries=0,
        trigger_rule="none_failed",
    )
    publish_open_data = step(
        "publish_open_data",
        f"{PY} -m airtrace.publish.open_data push",
        retries=2,
    )

    # Fix 6: daily smog alerts. Built into the open dataset BEFORE publishing (the published
    # history is how the next run knows what was already announced), sent AFTER publishing
    # succeeded, so an alert is never sent twice. Phone notifications go through ntfy.
    build_alerts = step("build_alerts", f"{PY} -m airtrace.publish.daily_alerts build", retries=1)
    send_alerts = step("send_alerts", f"{PY} -m airtrace.publish.daily_alerts send", retries=1)

    # Fix 5: every run adds a commit and the Hub keeps every old file version. On Sundays,
    # after all pushes, squash the history of the lake and of the open dataset (its monthly
    # snapshot tags survive). Skipped (exit 99) on other days.
    compact_repos = step(
        "compact_repos",
        'if [ "$(date -u +%u)" != "7" ]; then echo "Compaction runs on Sundays"; exit 99; fi; '
        f"{PY} -m airtrace.common.lake_sync compact lake && "
        f"({PY} -m airtrace.common.lake_sync compact open; rc=$?; "
        "[ $rc -eq 0 ] || [ $rc -eq 99 ] || exit $rc)",
        retries=1,
        trigger_rule="none_failed",
    )

    check_keys >> collect_bronze >> pull_lake >> build_silver >> [push_silver, dbt_build_duckdb]
    dbt_build_duckdb >> [dbt_docs, forecast_issue, forecast_backtest]
    [forecast_issue, forecast_backtest] >> push_forecast
    [forecast_issue, forecast_backtest] >> load_bigquery >> dbt_build_bigquery
    [forecast_issue, forecast_backtest] >> export_open_data >> build_alerts
    build_alerts >> publish_open_data >> send_alerts
    [push_silver, push_forecast, publish_open_data] >> compact_repos
