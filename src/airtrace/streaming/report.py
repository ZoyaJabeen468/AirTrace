"""Summarise a streaming run (Module 2): readings, rolling windows, alerts and latency.

    python -m airtrace.streaming.report

Prints a Markdown report (also to the GitHub job summary) and exits 1 if BO-4 failed:
an alert took 60 seconds or more from reading to delivery, or no alert was produced
although a smog episode was simulated.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

from airtrace.common.config import get_settings

TARGET_S = 60.0


def percentile(values: list[float], q: float) -> float:
    values = sorted(values)
    k = (len(values) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (k - lo)


def build_report(alerts: list[dict], rolling_rows: int, expect_alert: bool) -> tuple[str, bool]:
    lines = ["### 📡 Streaming run (Module 2)", ""]
    lines.append(f"- Rolling-window updates written: **{rolling_rows:,}**")
    lines.append(f"- Alerts delivered: **{len(alerts)}**")
    ok = True
    if alerts:
        lat = [a["latency_s"] for a in alerts]
        p50, p95, worst = statistics.median(lat), percentile(lat, 0.95), max(lat)
        ok = worst < TARGET_S
        lines.append(
            f"- End-to-end latency (reading → message): median **{p50:.1f} s**, "
            f"p95 **{p95:.1f} s**, max **{worst:.1f} s** "
            f"→ BO-4 (< {TARGET_S:.0f} s) {'✅ met' if ok else '❌ missed'}"
        )
        lines += [
            "",
            "| City | Kind | Level | PM2.5 (15 min) | Latency s | Delivery |",
            "|---|---|---|---|---|---|",
        ]
        for a in alerts:
            lines.append(
                f"| {a['city_code']} | {a['kind']} | {a['level']} | {a['pm25_15min']:.0f} "
                f"| {a['latency_s']:.1f} | {a['delivery']} |"
            )
    elif expect_alert:
        ok = False
        lines.append("- ❌ A smog episode was simulated but no alert arrived")
    return "\n".join(lines), ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expect-alert", action="store_true")
    args = parser.parse_args(argv)

    stream = get_settings().data_dir / "stream"
    path = stream / "alerts_sent.jsonl"
    alerts = (
        [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
        if path.exists()
        else []
    )
    rolling_rows = 0
    if (stream / "rolling").exists():
        import pyarrow.dataset as ds

        rolling_rows = ds.dataset(stream / "rolling", format="parquet").count_rows()
    text, ok = build_report(alerts, rolling_rows, args.expect_alert)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
