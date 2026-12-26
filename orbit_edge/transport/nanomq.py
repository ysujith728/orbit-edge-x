"""Optional metadata-only NanoMQ QoS 1 adapter (SOR-16).

No MQTT client package is required by default. Inject an MqttPublisher for
offline unit tests or wrap a local paho-mqtt client when evaluating a real
NanoMQ broker. Task execution stays on the authoritative HTTP control channel.
"""

from __future__ import annotations

import re
import time
from typing import Any

from .interface import MqttPublisher
from .models import (
    DEFAULT_MAX_BODY_BYTES,
    Contract,
    ContractError,
    PayloadTooLargeError,
    PeerTask,
    TransportUnavailableError,
    canonical_json_bytes,
    normalize_event,
)

TELEMETRY_TOPIC = "orbit/v1/nodes/{node_id}/telemetry"
TRACKS_TOPIC = "orbit/v1/nodes/{node_id}/tracks"
LEGACY_TELEMETRY_TOPIC = "orbit/nodes/{node_id}/telemetry"

_NODE_ID_RE = re.compile(r"^[^/+#\s\x00]{1,128}$")


def build_topic(node_id: str, channel: str = "telemetry", *, legacy: bool = False) -> str:
    if not isinstance(node_id, str) or not _NODE_ID_RE.match(node_id):
        raise ContractError("node_id contains characters invalid for MQTT topics")
    if legacy:
        if channel != "telemetry":
            raise ContractError("legacy topic migration is only defined for telemetry")
        return LEGACY_TELEMETRY_TOPIC.format(node_id=node_id)
    if channel == "telemetry":
        return TELEMETRY_TOPIC.format(node_id=node_id)
    if channel == "tracks":
        return TRACKS_TOPIC.format(node_id=node_id)
    raise ContractError(f"unsupported metadata channel: {channel!r}")


class PublishRecord(Contract):
    topic: str
    event_id: str
    qos: int
    payload_bytes: int
    duration_ms: float
    simulated_broker: bool


class NanoMqMetadataAdapter:
    """Optional QoS 1 metadata publisher for NanoMQ evaluation."""

    def __init__(
        self,
        publisher: MqttPublisher | None = None,
        *,
        qos: int = 1,
        max_payload_bytes: int = DEFAULT_MAX_BODY_BYTES,
        simulated_broker: bool = False,
    ) -> None:
        if qos not in {0, 1, 2}:
            raise ValueError("MQTT QoS must be 0, 1, or 2")
        if max_payload_bytes <= 0:
            raise ValueError("max_payload_bytes must be positive")
        self.publisher = publisher
        self.qos = qos
        self.max_payload_bytes = max_payload_bytes
        self.simulated_broker = simulated_broker

    def publish_metadata(
        self,
        event: Any,
        *,
        channel: str = "telemetry",
        legacy: bool = False,
    ) -> PublishRecord:
        if self.publisher is None:
            raise TransportUnavailableError(
                "NanoMQ broker/publisher is not configured; use HTTP transport or inject a publisher"
            )
        event_id, normalized = normalize_event(event)
        node_id = normalized.get("node_id")
        if not isinstance(node_id, str):
            raise ContractError("node_id is required to construct NanoMQ topic")
        topic = build_topic(node_id, channel=channel, legacy=legacy)
        payload = canonical_json_bytes(normalized)
        if len(payload) > self.max_payload_bytes:
            raise PayloadTooLargeError(
                f"metadata payload exceeds {self.max_payload_bytes} bytes"
            )
        started_ns = time.perf_counter_ns()
        self.publisher.publish(topic, payload, qos=self.qos)
        elapsed_ms = (time.perf_counter_ns() - started_ns) / 1_000_000.0
        return PublishRecord(
            topic=topic,
            event_id=event_id,
            qos=self.qos,
            payload_bytes=len(payload),
            duration_ms=round(elapsed_ms, 3),
            simulated_broker=self.simulated_broker,
        )

    def submit_task(self, task: PeerTask) -> None:
        _ = task
        raise TransportUnavailableError(
            "NanoMQ adapter is metadata-only; task commands must use the HTTP control channel"
        )
