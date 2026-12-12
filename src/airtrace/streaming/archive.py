"""Save one streaming run's delivered alerts in the lake, so the dashboard can show them.

    python -m airtrace.streaming.archive      # data/stream/alerts_sent.jsonl
                                              #   -> data/alerts/run_date=D/alerts__<ts>.parquet
    python -m airtrace.common.lake_sync push alerts

Every row is marked as coming from a *test run*: the rolling averages mix the live
Open-Meteo readings with simulated street sensors, and one city gets a simulated smog
episode (`smog_city`). The dashboard must say so.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime

from airtrace.common.config import get_settings, load_cities
from airtrace.common.logging import get_logger
from airtrace.streaming.alerts import format_message

log = get_logger("stream.archive")


def load_alerts(
    text: str, run_id: str, smog_city: str, names: dict[str, tuple[str, str]] | None = None
) -> list[dict]:
    """Rows for the archive. `names` maps city code -> (English, Urdu) for the message."""
    if names is None:
        names = {c.code: (c.name, c.name_ur) for c in load_cities().cities}
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        a = json.loads(line)
        en, ur = names.get(a["city_code"], (a["city_code"], a["city_code"]))
        # the message as sent: Urdu block first, then English
        ur_part, _, en_part = format_message(a, en, ur).partition("\n\n")
        rows.append(
            {
                "alert_id": a["alert_id"],
                "kind": a["kind"],
                "city_code": a["city_code"],
                "level": int(a["level"]),
                "pm25_15min": float(a["pm25_15min"]),
                "sensors": int(a.get("sensors") or 0),
                "alert_created_at": a["alert_created_at"],
                "delivered_at": a.get("delivered_at"),
                "latency_s": a.get("latency_s"),
                "delivery": a.get("delivery"),
                "run_id": run_id,
                "smog_city": smog_city,
                "is_simulated_smog": a["city_code"] == smog_city,
                "message_ur": ur_part,
                "message_en": en_part,
            }
        )
    return rows


def main() -> int:
    import pyarrow as pa
    import pyarrow.parquet as pq

    s = get_settings()
    src = s.data_dir / "stream" / "alerts_sent.jsonl"
    if not src.exists():
        log.warning("No alerts file at %s: nothing to archive", src)
        return 0
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    rows = load_alerts(src.read_text(encoding="utf-8"), run_id, os.environ.get("SMOG_CITY", ""))
    if not rows:
        log.warning("The alerts file is empty: nothing to archive")
        return 0
    now = datetime.now(UTC)
    out = (
        s.data_dir / "alerts" / f"run_date={now:%Y-%m-%d}" / f"alerts__{now:%Y%m%dT%H%M%S}.parquet"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), out)
    log.info("Archived %d alerts to %s", len(rows), out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
