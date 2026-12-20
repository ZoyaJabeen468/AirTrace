"""Module 8: run records (Airflow itself is checked in CI, it doesn't run on Windows)."""

from __future__ import annotations

import ast
import json
from datetime import UTC, datetime
from pathlib import Path

from airtrace.orchestration import run_record

T0 = datetime(2026, 12, 12, 3, 15, tzinfo=UTC)
DAGS = Path(__file__).resolve().parents[1] / "airflow" / "dags"


def ts(minutes: float) -> datetime:
    return T0.replace(minute=15 + int(minutes))


RUN = {
    "dag_id": "airtrace_batch",
    "run_id": "manual__x",
    "state": "DagRunState.FAILED",
    "start": ts(0),
    "end": ts(20),
}
TASKS = [
    {"task_id": "load_bigquery", "state": "skipped", "tries": 1, "start": ts(18), "end": ts(18)},
    {"task_id": "check_keys", "state": "success", "tries": 1, "start": ts(0), "end": ts(1)},
    {"task_id": "collect_bronze", "state": "failed", "tries": 3, "start": ts(1), "end": ts(17)},
    {"task_id": "pull_bronze", "state": "upstream_failed", "tries": 0, "start": None, "end": None},
]


def test_record_normalises_states_and_orders_tasks_by_start():
    rec = run_record.make_record(RUN, TASKS, {"GITHUB_SHA": "abc", "GITHUB_EVENT_NAME": "schedule"})
    assert rec["state"] == "failed"  # enum text "DagRunState.FAILED" cleaned up
    assert [t["task_id"] for t in rec["tasks"]] == [
        "check_keys",
        "collect_bronze",
        "load_bigquery",
        "pull_bronze",  # never-started last
    ]
    assert rec["duration_s"] == 1200 and rec["trigger"] == "schedule"
    assert rec["tasks"][1]["tries"] == 3


def test_record_is_written_under_its_date(tmp_path):
    rec = run_record.make_record(RUN, TASKS, {})
    path = run_record.write_record(rec, tmp_path)
    assert path.parent.name == "date=2026-12-12"
    assert json.loads(path.read_text(encoding="utf-8"))["run_id"] == "manual__x"


def test_summary_table_and_problems():
    rec = run_record.make_record(RUN, TASKS, {})
    md = run_record.summary_markdown(rec)
    assert "| collect_bronze | ❌ failed | 3 |" in md
    assert run_record.problems(rec) == [
        "airtrace_batch ended failed (failed: collect_bronze, pull_bronze)"
    ]
    ok = dict(rec, state="success")
    assert run_record.problems(ok, {"collect_bronze": "3"}) == []
    assert run_record.problems(ok, {"collect_bronze": "1"}) == [
        "collect_bronze took 3 tries, expected 1"
    ]


def test_batch_dag_declares_every_step_in_order():
    # Parse the DAG file as text (no Airflow needed) and check the dependency lines.
    src = (DAGS / "airtrace_batch.py").read_text(encoding="utf-8")
    ast.parse(src)
    assert (
        "check_keys >> collect_bronze >> pull_lake >> build_silver >> "
        "[push_silver, dbt_build_duckdb]"
    ) in src
    assert "dbt_build_duckdb >> [dbt_docs, forecast_issue, forecast_backtest]" in src
    assert "[forecast_issue, forecast_backtest] >> push_forecast" in src
    assert "[forecast_issue, forecast_backtest] >> load_bigquery >> dbt_build_bigquery" in src
    assert "[forecast_issue, forecast_backtest] >> export_open_data >> build_alerts" in src
    assert "build_alerts >> publish_open_data >> send_alerts" in src
    assert "[push_silver, push_forecast, publish_open_data] >> compact_repos" in src


def test_a_service_outage_does_not_fail_the_key_check(monkeypatch, capsys):
    # Found in the first Airflow run: OpenAQ returned HTTP 500 and check_keys
    # blocked the whole pipeline. An outage says nothing about the key.
    from airtrace import check_keys

    def down(_settings):
        raise check_keys.ServiceDown("service unavailable (HTTP 500)")

    def rejected(_settings):
        raise RuntimeError("key rejected (HTTP 401)")

    monkeypatch.setattr(check_keys, "get_settings", lambda: None)
    monkeypatch.setattr(check_keys, "CHECKS", [("OpenAQ", down)])
    assert check_keys.main() == 0
    assert "WARN  OpenAQ" in capsys.readouterr().out

    monkeypatch.setattr(check_keys, "CHECKS", [("OpenAQ", down), ("FIRMS", rejected)])
    assert check_keys.main() == 1


def test_server_errors_become_service_down(monkeypatch):
    import pytest
    import requests

    from airtrace import check_keys

    class R:
        status_code = 503

    monkeypatch.setattr(requests, "get", lambda *a, **k: R())
    with pytest.raises(check_keys.ServiceDown):
        check_keys._get("https://example.invalid")
