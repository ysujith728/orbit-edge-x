"""Deterministic fixtures and standalone demo for CORE-08."""

from dataclasses import asdict
from pathlib import Path
import tempfile
from typing import Any

from .models import EventAck, OutboxConfig, OutboxStatus
from .store import DurableOutbox


def make_detection_fixture(
    event_id: str,
    *,
    node_id: str = "node-a",
    camera_id: str = "cam-a",
    frame_seq: int = 1,
    captured_at_ms: int = 1_700_000_000_000,
    bright_pixels: int = 128,
) -> dict[str, Any]:
    return {
        "event_id": event_id,
        "node_id": node_id,
        "camera_id": camera_id,
        "frame_seq": frame_seq,
        "captured_at_ms": captured_at_ms,
        "bright_pixels": bright_pixels,
        "synthetic": True,
        "schema_version": 1,
    }


def make_track_fixture(
    event_id: str,
    *,
    node_id: str = "node-a",
    camera_id: str = "cam-a",
    timestamp_ms: int = 1_700_000_000_100,
    local_track_id: str = "track-1",
    label: str = "person",
    bbox: tuple[float, float, float, float] = (0.1, 0.2, 0.4, 0.8),
) -> dict[str, Any]:
    return {
        "event_id": event_id,
        "node_id": node_id,
        "camera_id": camera_id,
        "timestamp_ms": timestamp_ms,
        "local_track_id": local_track_id,
        "label": label,
        "bbox": list(bbox),
        "synthetic": True,
        "schema_version": 1,
    }


class ReceiverFixture:
    """In-memory receiver deduplicating by event_id for standalone testing."""

    def __init__(self) -> None:
        self.accepted_events: dict[str, dict[str, Any]] = {}
        self.deliveries: int = 0

    def receive(self, event: dict[str, Any]) -> EventAck:
        self.deliveries += 1
        event_id = event["event_id"]
        is_duplicate = event_id in self.accepted_events
        if not is_duplicate:
            self.accepted_events[event_id] = event
        return EventAck(
            event_id=event_id,
            accepted=True,
            duplicate=is_duplicate,
        )


def run_fixture_demo() -> dict[str, Any]:
    """Run a reproducible standalone CORE-08 scenario without peer modules."""
    now = [1_000_000]

    def clock() -> int:
        return now[0]

    def fixed_rng() -> float:
        return 0.5  # neutral jitter

    e1 = make_detection_fixture("00000000-0000-0000-0000-000000000001", frame_seq=1)
    e2 = make_track_fixture("00000000-0000-0000-0000-000000000002", local_track_id="t-1")
    e3 = make_detection_fixture("00000000-0000-0000-0000-000000000003", frame_seq=2)
    e_bad_ver = dict(e1, schema_version=99)

    config = OutboxConfig(
        max_entries=100,
        max_bytes=1_000_000,
        max_attempts=3,
        base_delay_ms=100,
        max_delay_ms=500,
        jitter_ratio=0.0,
        send_timeout_ms=1_000,
    )
    receiver = ReceiverFixture()

    with tempfile.TemporaryDirectory(prefix="orbit-c08-") as tmp:
        db_path = Path(tmp) / "outbox.sqlite3"

        # Phase 1: disconnected insert + duplicate/invalid rejection
        with DurableOutbox(db_path, config, clock_ms=clock, rng=fixed_rng) as outbox:
            r1 = outbox.enqueue(e1)
            r1_dup = outbox.enqueue(e1)
            r2 = outbox.enqueue(e2)
            r3 = outbox.enqueue(e3)
            r_bad = outbox.enqueue(e_bad_ver)

            # Simulate link down
            offline_flush = outbox.flush(
                lambda _evt: (_ for _ in ()).throw(ConnectionError("link down"))
            )
            stats_offline = outbox.stats()

        # Phase 2: restart/reopen DB and simulate partial replay + invalid ack + timeout
        with DurableOutbox(db_path, config, clock_ms=clock, rng=fixed_rng) as outbox:
            now[0] += 200

            def partial_sender(event: dict[str, Any]) -> Any:
                eid = event["event_id"]
                if eid == e1["event_id"]:
                    return receiver.receive(event)
                if eid == e2["event_id"]:
                    return {"event_id": e1["event_id"], "accepted": True, "duplicate": False}
                raise TimeoutError("receiver timed out")

            partial_flush = outbox.flush(partial_sender)

            # Phase 3: recover e2, exhaust retries on e3
            now[0] += 1_000
            second_flush = outbox.flush(
                lambda evt: receiver.receive(evt)
                if evt["event_id"] == e2["event_id"]
                else (_ for _ in ()).throw(TimeoutError("still failing"))
            )
            stats_final = outbox.stats()
            dead_ids = [
                entry.event_id for entry in outbox.list_entries(OutboxStatus.DEAD_LETTER)
            ]

    return {
        "core": "CORE-08",
        "synthetic": True,
        "enqueue_results": {
            "e1": r1.status,
            "e1_duplicate": r1_dup.status,
            "e2": r2.status,
            "e3": r3.status,
            "bad_version": r_bad.status,
        },
        "offline_flush": asdict(offline_flush),
        "stats_after_offline": asdict(stats_offline),
        "partial_flush": asdict(partial_flush),
        "recovery_flush": asdict(second_flush),
        "final_stats": asdict(stats_final),
        "receiver_unique_accepted_ids": sorted(receiver.accepted_events.keys()),
        "dead_letter_ids": dead_ids,
    }
