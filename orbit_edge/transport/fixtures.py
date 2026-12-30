"""Deterministic synthetic fixtures for standalone CORE-04 checks."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from orbit_edge.contracts import DetectionEvent as StarterDetectionEvent

from .models import PeerTask, encode_payload_bytes, now_ms

FIXTURE_EVENT_ID = "11111111-1111-4111-8111-111111111111"
FIXTURE_DETECTION_EVENT_ID = "22222222-2222-4222-8222-222222222222"
FIXTURE_TASK_ID = "33333333-3333-4333-8333-333333333333"
FIXTURE_NODE_ID = "worker-a"
FIXTURE_TOKEN = "core04-fixture-token"  # noqa: S105 - synthetic test-only fixture


def starter_detection_event(event_id: str = FIXTURE_EVENT_ID) -> StarterDetectionEvent:
    """Return a deterministic starter DetectionEvent fixture."""
    return StarterDetectionEvent(
        event_id=event_id,
        node_id=FIXTURE_NODE_ID,
        camera_id=f"{FIXTURE_NODE_ID}-camera",
        frame_seq=1,
        captured_at_ms=1_735_000_000_000,
        bright_pixels=42,
        synthetic=True,
    )


def v1_detection_event_dict(
    event_id: str = FIXTURE_DETECTION_EVENT_ID,
    *,
    extra_field: str = "additive-ok",
) -> dict[str, Any]:
    """Return a shared.detection.DetectionEvent-shaped v1 dict with an additive field."""
    return {
        "event_id": event_id,
        "node_id": FIXTURE_NODE_ID,
        "camera_id": "camera-a",
        "frame_seq": 7,
        "captured_at_ms": 1_735_000_000_500,
        "detections": [
            {
                "label": "person",
                "bbox_xyxy": [10.0, 20.0, 120.0, 240.0],
                "confidence": 0.91,
                "class_id": 0,
            }
        ],
        "synthetic": True,
        "schema_version": 1,
        "future_metadata": extra_field,
    }


def peer_task_fixture(
    task_id: str = FIXTURE_TASK_ID,
    *,
    attempt: int = 1,
    capability: str = "fixture_echo",
    assignment_epoch: int = 1,
    deadline_ms: int | None = None,
    payload_ref: str | None = "fixture://frame/0007",
    payload_bytes: bytes | None = None,
) -> PeerTask:
    return PeerTask(
        task_id=task_id,
        attempt=attempt,
        source_node=FIXTURE_NODE_ID,
        capability=capability,
        payload_ref=payload_ref,
        payload_b64=encode_payload_bytes(payload_bytes) if payload_bytes is not None else None,
        deadline_ms=deadline_ms if deadline_ms is not None else now_ms() + 5_000,
        assignment_epoch=assignment_epoch,
    )


@dataclass
class FakeMqttPublisher:
    """In-memory MqttPublisher stub for offline NanoMQ adapter tests."""

    published: list[tuple[str, bytes, int]] = field(default_factory=list)

    def publish(self, topic: str, payload: bytes, qos: int = 1) -> None:
        self.published.append((topic, payload, qos))
