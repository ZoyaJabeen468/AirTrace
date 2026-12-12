"""Turn an Airflow run into a small JSON record and a Markdown table.

Standard library only, so it can be imported from Airflow's own environment and
unit-tested on a laptop where Airflow isn't installed (Airflow doesn't run on Windows).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

ICONS = {
    "success": "✅",
    "failed": "❌",
    "skipped": "⏭️",
    "upstream_failed": "⛔",
    "up_for_retry": "🔁",
}


def _iso(ts: datetime | None) -> str | None:
    return ts.isoformat() if ts else None


def _seconds(start: datetime | None, end: datetime | None) -> float | None:
    return round((end - start).total_seconds(), 1) if start and end else None


def _state(value: object) -> str:
    """Airflow states are enums; str() of them can read 'DagRunState.SUCCESS'."""
    text = str(value)
    return text.split(".")[-1].lower()


def make_record(run: Mapping, tasks: list[Mapping], env: Mapping[str, str]) -> dict:
    return {
        "dag_id": run["dag_id"],
        "run_id": run["run_id"],
        "state": _state(run["state"]),
        "started_utc": _iso(run.get("start")),
        "ended_utc": _iso(run.get("end")),
        "duration_s": _seconds(run.get("start"), run.get("end")),
        "git_sha": env.get("GITHUB_SHA"),
        "github_run_id": env.get("GITHUB_RUN_ID"),
        "trigger": env.get("GITHUB_EVENT_NAME", "local"),
        "tasks": [
            {
                "task_id": t["task_id"],
                "state": _state(t["state"]),
                "tries": t.get("tries"),
                "started_utc": _iso(t.get("start")),
                "duration_s": _seconds(t.get("start"), t.get("end")),
            }
            for t in sorted(tasks, key=lambda t: (t.get("start") is None, t.get("start") or 0))
        ],
    }


def write_record(record: dict, out_dir: Path) -> Path:
    started = record["started_utc"] or "unknown"
    day = started[:10]
    stamp = started[:19].replace("-", "").replace(":", "")
    path = out_dir / f"date={day}" / f"{record['dag_id']}__{stamp}Z.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path


def summary_markdown(record: dict) -> str:
    head = ICONS.get(record["state"], "•")
    dur = record["duration_s"]
    lines = [
        f"### {head} `{record['dag_id']}`: {record['state']}"
        + (f" in {dur / 60:.1f} min" if dur else ""),
        "",
        "| Task | State | Tries | Seconds |",
        "|---|---|---|---|",
    ]
    for t in record["tasks"]:
        icon = ICONS.get(t["state"], "•")
        secs = "" if t["duration_s"] is None else f"{t['duration_s']:.0f}"
        lines.append(f"| {t['task_id']} | {icon} {t['state']} | {t['tries']} | {secs} |")
    return "\n".join(lines)


def problems(record: dict, expect_tries: Mapping[str, str] | None = None) -> list[str]:
    """Reasons to fail the job: the run failed, or a task didn't take the expected tries."""
    out = []
    if record["state"] != "success":
        bad = [t["task_id"] for t in record["tasks"] if t["state"] in ("failed", "upstream_failed")]
        out.append(f"{record['dag_id']} ended {record['state']} (failed: {', '.join(bad) or '?'})")
    by_id = {t["task_id"]: t for t in record["tasks"]}
    for task_id, n in (expect_tries or {}).items():
        got = by_id.get(task_id, {}).get("tries")
        if got != int(n):
            out.append(f"{task_id} took {got} tries, expected {n}")
    return out
