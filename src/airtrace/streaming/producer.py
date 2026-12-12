"""Publish live and simulated PM2.5 readings to Kafka (Module 2 FE-1).

    python -m airtrace.streaming.producer --minutes 12 --smog LHE:180

* LIVE: Open-Meteo's current PM2.5 for all 20 cities, fetched every few minutes
  (one request, no key). Topic airtrace.readings.live.
* SIMULATED: 3 virtual street sensors per city, one reading every few seconds each.
  They start near the live value and drift like real sensors (random walk + noise).
  Topic airtrace.readings.sim.
* --smog CITY:SECONDS starts a smog episode in one city after SECONDS: its simulated
  sensors climb to hazardous levels over three minutes, to test the alert path end to end.

Every message carries the time it was measured (event time) and the time it was sent
(produced_at), so the latency to the alert can be measured.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
import uuid
from datetime import UTC, datetime

import requests

from airtrace.common.config import load_cities
from airtrace.common.logging import get_logger
from airtrace.streaming.kafka_io import TOPIC_LIVE, TOPIC_SIM, make_producer

log = get_logger("stream.producer")
AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def fetch_live(cities) -> list[dict]:
    """Current PM2.5 for every city in one Open-Meteo request."""
    r = requests.get(
        AQ_URL,
        params={
            "latitude": ",".join(str(c.lat) for c in cities),
            "longitude": ",".join(str(c.lon) for c in cities),
            "current": "pm2_5",
            "timezone": "GMT",
        },
        timeout=30,
    )
    r.raise_for_status()
    body = r.json()
    body = body if isinstance(body, list) else [body]
    out = []
    for city, item in zip(cities, body, strict=True):
        cur = item.get("current", {})
        if cur.get("pm2_5") is None:
            continue
        out.append(
            {
                "event_id": str(uuid.uuid4()),
                "source": "live",
                "provider": "open-meteo",
                "sensor_id": f"cams-{city.code}",
                "city_code": city.code,
                "pm25": float(cur["pm2_5"]),
                "event_ts": cur["time"] + ":00Z" if len(cur["time"]) == 16 else cur["time"],
            }
        )
    return out


class Simulator:
    """Virtual street sensors that wander around a city's live value."""

    def __init__(self, base: dict[str, float], per_city: int = 3, seed: int = 7):
        self.rng = random.Random(seed)
        self.base = dict(base)
        self.value = {
            f"sim-{c}-{i}": max(5.0, v * self.rng.uniform(0.8, 1.3))
            for c, v in base.items()
            for i in range(1, per_city + 1)
        }
        self.smog: dict[str, float] = {}  # city -> time the episode started

    def start_smog(self, city: str, at: float) -> None:
        self.smog[city] = at

    def step(self, t: float) -> list[dict]:
        out = []
        for sensor, v in self.value.items():
            city = sensor.split("-")[1]
            target = self.base[city]
            if city in self.smog and t >= self.smog[city]:
                ramp = min(1.0, (t - self.smog[city]) / 180)  # 3 minutes to the peak
                target = self.base[city] + ramp * (320 - self.base[city])
            # random walk pulled towards the target, plus measurement noise
            v = v + 0.25 * (target - v) + self.rng.gauss(0, 0.04 * target)
            self.value[sensor] = max(1.0, v)
            out.append(
                {
                    "event_id": str(uuid.uuid4()),
                    "source": "simulated",
                    "provider": "simulator",
                    "sensor_id": sensor,
                    "city_code": city,
                    "pm25": round(self.value[sensor], 1),
                    "event_ts": now_iso(),
                }
            )
        return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--minutes", type=float, default=12)
    parser.add_argument("--sim-every", type=float, default=5, help="seconds between readings")
    parser.add_argument("--live-every", type=float, default=300, help="seconds between fetches")
    parser.add_argument("--smog", default=None, help="CITY:SECONDS, e.g. LHE:180")
    args = parser.parse_args(argv)

    cities = load_cities().cities
    producer = make_producer()
    live = fetch_live(cities)
    base = {r["city_code"]: r["pm25"] for r in live}
    for c in cities:
        base.setdefault(c.code, 40.0)  # fallback if a city had no live value
    sim = Simulator(base)
    t0 = time.monotonic()
    if args.smog:
        city, delay = args.smog.split(":")
        sim.start_smog(city.upper(), float(delay))
        log.info("Smog episode in %s will start after %s s", city.upper(), delay)

    sent = {"live": 0, "simulated": 0}

    def publish(topic: str, rows: list[dict]) -> None:
        for row in rows:
            row["produced_at"] = now_iso()
            producer.send(topic, key=row["city_code"], value=row)
        if rows:
            sent[rows[0]["source"]] += len(rows)

    publish(TOPIC_LIVE, live)
    next_live = args.live_every
    while (elapsed := time.monotonic() - t0) < args.minutes * 60:
        publish(TOPIC_SIM, sim.step(elapsed))
        if elapsed >= next_live:
            try:
                fresh = fetch_live(cities)
                publish(TOPIC_LIVE, fresh)
                sim.base.update({r["city_code"]: r["pm25"] for r in fresh})
            except requests.RequestException as exc:  # keep simulating if the API is down
                log.warning("Live fetch failed: %s", type(exc).__name__)
            next_live += args.live_every
        producer.flush()
        time.sleep(args.sim_every)
    producer.flush()
    producer.close()
    log.info("Published %d live and %d simulated readings", sent["live"], sent["simulated"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
