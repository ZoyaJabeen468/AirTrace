"""Deliver alerts in Urdu and English through a Telegram bot (Module 2 FE-4).

    python -m airtrace.streaming.alert_bot --run-seconds 900

Reads the airtrace.alerts topic and sends each alert as one bilingual message. With
TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID set, messages go to that chat or channel;
without them the bot runs in DRY-RUN mode and only logs what it would send.

For every alert it records the end-to-end latency: from the moment the newest reading
behind the alert was sent to Kafka, to the moment the message was delivered (BO-4 asks
for under 60 seconds). Results go to data/stream/alerts_sent.jsonl.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import UTC, datetime

import requests

from airtrace.common.config import get_settings, load_cities
from airtrace.common.logging import get_logger
from airtrace.streaming.alerts import format_message
from airtrace.streaming.kafka_io import BOOTSTRAP, TOPIC_ALERTS

log = get_logger("stream.bot")


def send_telegram(token: str, chat_id: str, text: str) -> None:
    r = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        timeout=20,
    )
    if r.status_code != 200:  # never echo the URL: it contains the token
        raise RuntimeError(f"Telegram refused the message (HTTP {r.status_code})")


def latency_seconds(alert: dict, delivered: datetime) -> float:
    start = datetime.fromisoformat(alert["trigger_produced_at"])
    return round((delivered - start).total_seconds(), 2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-seconds", type=int, default=900)
    args = parser.parse_args(argv)

    from kafka import KafkaConsumer

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    live = bool(token and chat_id)
    log.info(
        "Alert bot started (%s)", "sending to Telegram" if live else "DRY-RUN: no Telegram secrets"
    )
    cities = {c.code: c for c in load_cities().cities}

    out = get_settings().data_dir / "stream" / "alerts_sent.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    consumer = KafkaConsumer(
        TOPIC_ALERTS,
        bootstrap_servers=BOOTSTRAP,
        group_id="airtrace-alert-bot",  # Kafka remembers how far this group has read
        auto_offset_reset="earliest",
        value_deserializer=lambda b: json.loads(b.decode("utf-8")),
        consumer_timeout_ms=1000,
    )
    print("BOT READY", flush=True)
    t0 = time.monotonic()
    while time.monotonic() - t0 < args.run_seconds:
        for msg in consumer:  # returns after 1 s without messages
            alert = msg.value
            city = cities[alert["city_code"]]
            text = format_message(alert, city.name, city.name_ur)
            status = "dry_run"
            if live:
                try:
                    send_telegram(token, chat_id, text)
                    status = "sent"
                except (requests.RequestException, RuntimeError) as exc:
                    status = f"failed: {exc}"
                    log.error("Delivery failed for %s: %s", alert["alert_id"], exc)
            delivered = datetime.now(UTC)
            record = {
                **alert,
                "delivery": status,
                "delivered_at": delivered.isoformat(timespec="milliseconds"),
                "latency_s": latency_seconds(alert, delivered),
            }
            with out.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            log.info(
                "%s %s %s, latency %.1f s\n%s",
                status.upper(),
                alert["kind"],
                alert["city_code"],
                record["latency_s"],
                text,
            )
    consumer.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
