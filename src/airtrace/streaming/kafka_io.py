"""Kafka topics and small helpers shared by the producer, the Spark job and the bot."""

from __future__ import annotations

import json
import os

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "localhost:9092")

TOPIC_LIVE = "airtrace.readings.live"  # real readings from public APIs
TOPIC_SIM = "airtrace.readings.sim"  # simulated street sensors
TOPIC_ROLLING = "airtrace.rolling"  # rolling averages computed by Spark
TOPIC_ALERTS = "airtrace.alerts"  # threshold breaches
READINGS_PATTERN = r"airtrace\.readings\..*"

# partitions: messages with the same key (city) always land in the same partition,
# so each city's readings stay in order
TOPICS = {TOPIC_LIVE: 3, TOPIC_SIM: 3, TOPIC_ROLLING: 3, TOPIC_ALERTS: 1}


def create_topics(bootstrap: str = BOOTSTRAP) -> list[str]:
    from kafka.admin import KafkaAdminClient, NewTopic
    from kafka.errors import TopicAlreadyExistsError

    admin = KafkaAdminClient(bootstrap_servers=bootstrap, client_id="airtrace-admin")
    created = []
    for name, parts in TOPICS.items():
        try:
            admin.create_topics([NewTopic(name, num_partitions=parts, replication_factor=1)])
            created.append(name)
        except TopicAlreadyExistsError:
            pass
    admin.close()
    return created


def make_producer(bootstrap: str = BOOTSTRAP):
    from kafka import KafkaProducer

    return KafkaProducer(
        bootstrap_servers=bootstrap,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        acks="all",  # the broker confirms every message is stored
        linger_ms=20,
    )


if __name__ == "__main__":
    print("Created topics:", create_topics() or "none (already there)")
