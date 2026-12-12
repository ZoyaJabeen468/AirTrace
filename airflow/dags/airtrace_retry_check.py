"""A tiny DAG that proves automatic retries work (Module 8 FE-2).

Its only task fails on purpose on the first try and succeeds on the second.
CI runs it with `airflow dags test` and then checks the recorded try number is 2.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

with DAG(
    dag_id="airtrace_retry_check",
    description="Fails once on purpose, then succeeds on the automatic retry",
    schedule=None,
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["airtrace", "check"],
) as dag:
    BashOperator(
        task_id="flaky_step",
        bash_command=(
            'if [ "{{ ti.try_number }}" -lt 2 ]; then '
            'echo "Simulated failure on try {{ ti.try_number }}"; exit 1; fi; '
            'echo "Succeeded on try {{ ti.try_number }}"'
        ),
        retries=1,
        retry_delay=timedelta(seconds=5),
    )
