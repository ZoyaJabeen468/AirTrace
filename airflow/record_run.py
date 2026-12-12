"""Record the status of the latest run of a DAG (Module 8 FE-2).

Run with the *Airflow* environment's Python after `airflow dags test`:

    python airflow/record_run.py airtrace_batch [--expect-try flaky_step=2]

Reads the run and its task instances from Airflow's metadata database, writes a JSON
record to data/runs/pipeline/date=YYYY-MM-DD/, adds a table to the GitHub job summary
and exits 1 if the run did not succeed. The formatting logic lives in
airtrace.orchestration.run_record (plain Python, unit-tested without Airflow).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))  # the formatting module only needs the stdlib

from airtrace.orchestration import run_record  # noqa: E402


def latest_run(dag_id: str) -> tuple[dict, list[dict]]:
    from airflow.models.dagrun import DagRun
    from airflow.utils.session import create_session

    with create_session() as session:
        dr = (
            session.query(DagRun).filter(DagRun.dag_id == dag_id).order_by(DagRun.id.desc()).first()
        )
        if dr is None:
            raise SystemExit(f"No run of {dag_id} found: the DAG never started")
        run = {
            "dag_id": dr.dag_id,
            "run_id": dr.run_id,
            "state": str(dr.state),
            "start": dr.start_date,
            "end": dr.end_date,
        }
        tasks = [
            {
                "task_id": ti.task_id,
                "state": str(ti.state) if ti.state else "not_run",
                "tries": ti.try_number,
                "start": ti.start_date,
                "end": ti.end_date,
            }
            for ti in dr.get_task_instances(session=session)
        ]
    return run, tasks


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dag_id")
    parser.add_argument("--out", default=str(REPO / "data" / "runs" / "pipeline"))
    parser.add_argument("--expect-try", action="append", default=[], metavar="TASK=N")
    args = parser.parse_args()

    run, tasks = latest_run(args.dag_id)
    record = run_record.make_record(run, tasks, os.environ)
    path = run_record.write_record(record, Path(args.out))
    summary = run_record.summary_markdown(record)
    print(summary)
    print(f"Recorded run status in {path}")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(summary + "\n")

    problems = run_record.problems(record, dict(e.split("=") for e in args.expect_try))
    for p in problems:
        print(f"::error::{p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
