"""Comprehensive tests for CORE-08 durable offline outbox (C08-T01, C08-T02, C08-T03)."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from orbit_edge.contracts import DetectionEvent
from orbit_edge.handover.models import TrackEvent
from orbit_edge.reliability.outbox import (
    DurableOutbox,
    EventAck,
    OutboxConfig,
    OutboxEventKind,
    OutboxStatus,
    RefusedForever,
)
from orbit_edge.reliability.outbox.fixtures import (
    ReceiverFixture,
    make_detection_fixture,
    make_track_fixture,
)


def _uuid(n: int) -> str:
    return f"00000000-0000-0000-0000-{n:012d}"


class FakeClock:
    def __init__(self, start_ms: int = 1_000_000) -> None:
        self.now = start_ms

    def __call__(self) -> int:
        return self.now

    def advance(self, delta_ms: int) -> None:
        self.now += delta_ms


def test_c08_t01_enqueue_valid_detection_and_track_fixtures(tmp_path: Path) -> None:
    clock = FakeClock()
    db_path = tmp_path / "outbox.sqlite3"
    starter_det = DetectionEvent.create("node-1", 42, 300, clock())
    v1_det = {
        "event_id": _uuid(2),
        "node_id": "node-1",
        "camera_id": "cam-1",
        "frame_seq": 7,
        "captured_at_ms": clock(),
        "detections": [
            {"label": "person", "bbox_xyxy": [10, 20, 100, 200], "confidence": 0.9}
        ],
        "synthetic": True,
        "schema_version": 1,
        "extra_future_field": "ignored-and-preserved",
    }
    track = TrackEvent(
        event_id=UUID(_uuid(3)),
        node_id="node-1",
        camera_id="cam-1",
        timestamp_ms=clock(),
        local_track_id="trk-9",
        label="person",
        bbox=(0.1, 0.2, 0.4, 0.8),
        synthetic=True,
        schema_version=1,
    )

    with DurableOutbox(db_path, clock_ms=clock) as outbox:
        assert outbox.enqueue(starter_det).status == "enqueued"
        assert outbox.enqueue(v1_det).status == "enqueued"
        assert outbox.enqueue(track).status == "enqueued"

        stats = outbox.stats()
        assert stats.pending_count == 3
        assert stats.sent_count == 0
        assert stats.dead_letter_count == 0
        assert stats.total_entries == 3
        assert stats.total_bytes > 0

        entries = outbox.list_entries(OutboxStatus.PENDING)
        assert [e.event_kind for e in entries] == [
            OutboxEventKind.DETECTION,
            OutboxEventKind.DETECTION,
            OutboxEventKind.TRACK,
        ]


@pytest.mark.parametrize(
    "bad_event",
    [
        "not-a-dict",
        {},
        dict(make_detection_fixture(_uuid(1)), schema_version=2),
        dict(make_detection_fixture(_uuid(1)), schema_version=True),
        dict(make_detection_fixture(_uuid(1)), event_id="not-a-uuid"),
        dict(make_detection_fixture(_uuid(1)), node_id=""),
        dict(make_detection_fixture(_uuid(1)), bright_pixels=-1),
        dict(make_detection_fixture(_uuid(1)), frame_seq=True),
        dict(make_detection_fixture(_uuid(1)), synthetic="yes"),
        {
            "event_id": _uuid(1),
            "node_id": "node-1",
            "camera_id": "cam-1",
            "frame_seq": 1,
            "captured_at_ms": 1,
            "detections": [{"label": "person", "bbox_xyxy": [10, 20, 5, 30], "confidence": 0.5}],
            "synthetic": True,
            "schema_version": 1,
        },
        dict(make_track_fixture(_uuid(2)), bbox=[0.8, 0.2, 0.4, 0.8]),
    ],
)
def test_c08_t01_rejects_malformed_and_unsupported_versions(
    tmp_path: Path, bad_event: Any
) -> None:
    db_path = tmp_path / "outbox.sqlite3"
    valid = make_detection_fixture(_uuid(10))

    with DurableOutbox(db_path) as outbox:
        assert outbox.enqueue(valid).status == "enqueued"
        res = outbox.enqueue(bad_event)
        assert res.status == "rejected"
        assert res.error

        stats = outbox.stats()
        assert stats.pending_count == 1
        assert outbox.get_entry(_uuid(10)) is not None


def test_c08_t01_bounded_storage_entries_and_bytes(tmp_path: Path) -> None:
    db_path = tmp_path / "outbox.sqlite3"
    cfg_entries = OutboxConfig(max_entries=2, max_bytes=10_000, max_event_bytes=2_000)

    with DurableOutbox(db_path, cfg_entries) as outbox:
        assert outbox.enqueue(make_detection_fixture(_uuid(1))).status == "enqueued"
        assert outbox.enqueue(make_detection_fixture(_uuid(2))).status == "enqueued"
        overflow = outbox.enqueue(make_detection_fixture(_uuid(3)))
        assert overflow.status == "rejected"
        assert overflow.error == "outbox capacity reached"
        assert outbox.stats().total_entries == 2
        assert outbox.stats().dropped_count == 1

    # Byte cap test
    byte_db = tmp_path / "bytes.sqlite3"
    sample = make_detection_fixture(_uuid(1))
    sample_size = len(json.dumps(sample, sort_keys=True, separators=(",", ":")).encode())
    cfg_bytes = OutboxConfig(
        max_entries=100,
        max_bytes=sample_size + 10,
        max_event_bytes=sample_size,
    )
    with DurableOutbox(byte_db, cfg_bytes) as outbox:
        assert outbox.enqueue(sample).status == "enqueued"
        res = outbox.enqueue(make_detection_fixture(_uuid(2)))
        assert res.status == "rejected"
        assert outbox.stats().dropped_count == 1

    # Single-event size cap test
    single_db = tmp_path / "single.sqlite3"
    cfg_single = OutboxConfig(max_entries=10, max_bytes=10_000, max_event_bytes=50)
    with DurableOutbox(single_db, cfg_single) as outbox:
        res = outbox.enqueue(make_detection_fixture(_uuid(1)))
        assert res.status == "rejected"
        assert "max_event_bytes" in (res.error or "")
        assert outbox.stats().dropped_count == 1


def test_c08_t02_disconnected_insert_restart_and_exact_unique_recovery(
    tmp_path: Path,
) -> None:
    clock = FakeClock()
    db_path = tmp_path / "outbox.sqlite3"
    cfg = OutboxConfig(base_delay_ms=100, max_delay_ms=1_000, jitter_ratio=0.0)
    events = [
        make_detection_fixture(_uuid(1), frame_seq=1),
        make_track_fixture(_uuid(2), local_track_id="t-2"),
        make_detection_fixture(_uuid(3), frame_seq=3),
    ]

    # Disconnected phase
    with DurableOutbox(db_path, cfg, clock_ms=clock, rng=lambda: 0.5) as outbox:
        for evt in events:
            assert outbox.enqueue(evt).status == "enqueued"
        # Duplicate insert suppressed
        assert outbox.enqueue(events[0]).status == "duplicate"

        offline = outbox.flush(
            lambda _evt: (_ for _ in ()).throw(ConnectionError("offline"))
        )
        assert offline.attempted == 3
        assert offline.acknowledged == 0
        assert offline.retried == 3
        assert outbox.stats().pending_count == 3
        assert outbox.stats().duplicate_suppressed_count == 1

    # Reopen after simulated process restart
    receiver = ReceiverFixture()
    with DurableOutbox(db_path, cfg, clock_ms=clock, rng=lambda: 0.5) as outbox:
        assert outbox.stats().pending_count == 3
        assert outbox.stats().retry_count == 3
        assert outbox.stats().duplicate_suppressed_count == 1

        # Before backoff expires, nothing is due yet.
        early = outbox.flush(receiver.receive)
        assert early.attempted == 0

        # After backoff expires, all pending events drain cleanly.
        clock.advance(100)
        recovered = outbox.flush(receiver.receive)
        assert recovered.attempted == 3
        assert recovered.acknowledged == 3
        assert outbox.stats().total_entries == 0
        assert outbox.stats().acked_count == 3
        assert set(receiver.accepted_events.keys()) == {_uuid(1), _uuid(2), _uuid(3)}


def test_c08_t02_duplicate_ack_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "outbox.sqlite3"
    evt = make_detection_fixture(_uuid(1))

    with DurableOutbox(db_path) as outbox:
        outbox.enqueue(evt)
        first = outbox.acknowledge(
            EventAck(event_id=UUID(_uuid(1)), accepted=True, duplicate=False)
        )
        assert first.status == "acknowledged"
        assert first.deleted is True

        second = outbox.acknowledge(
            EventAck(event_id=UUID(_uuid(1)), accepted=True, duplicate=True)
        )
        assert second.status == "duplicate_ack"
        assert second.deleted is False
        assert outbox.stats().total_entries == 0
        assert outbox.stats().acked_count == 1


def test_c08_t02_duplicate_ack_from_receiver_deletes_row(tmp_path: Path) -> None:
    db_path = tmp_path / "outbox.sqlite3"
    evt = make_detection_fixture(_uuid(1))
    receiver = ReceiverFixture()
    receiver.receive(evt)  # Receiver already accepted event before restart.

    with DurableOutbox(db_path) as outbox:
        outbox.enqueue(evt)
        summary = outbox.flush(receiver.receive)
        assert summary.acknowledged == 1
        assert summary.duplicates == 1
        assert outbox.stats().total_entries == 0
        assert len(receiver.accepted_events) == 1


def test_c08_t02_timeout_reclaim_and_sender_timeout(tmp_path: Path) -> None:
    clock = FakeClock()
    db_path = tmp_path / "outbox.sqlite3"
    cfg = OutboxConfig(
        base_delay_ms=100,
        max_delay_ms=500,
        jitter_ratio=0.0,
        send_timeout_ms=1_000,
        max_attempts=3,
    )

    with DurableOutbox(db_path, cfg, clock_ms=clock, rng=lambda: 0.5) as outbox:
        outbox.enqueue(make_detection_fixture(_uuid(1)))

        # Async send returns None -> stays in `sent`
        s1 = outbox.flush(lambda _evt: None)
        assert s1.attempted == 1
        assert outbox.stats().sent_count == 1

        # Not yet timed out
        clock.advance(500)
        assert outbox.reclaim_timed_out() == (0, 0)
        assert outbox.stats().sent_count == 1

        # Now timed out -> returns to `pending`
        clock.advance(600)
        assert outbox.reclaim_timed_out() == (1, 0)
        assert outbox.stats().pending_count == 1
        assert outbox.stats().timeout_count == 1

        # Sender raises TimeoutError
        clock.advance(200)
        s2 = outbox.flush(lambda _evt: (_ for _ in ()).throw(TimeoutError("boom")))
        assert s2.timed_out == 1
        assert s2.retried == 1
        assert outbox.stats().timeout_count == 2
        assert outbox.stats().pending_count == 1


def test_c08_t02_invalid_ack_and_nack_never_delete_event(tmp_path: Path) -> None:
    clock = FakeClock()
    db_path = tmp_path / "outbox.sqlite3"
    cfg = OutboxConfig(base_delay_ms=50, max_delay_ms=500, jitter_ratio=0.0, max_attempts=10)
    evt = make_detection_fixture(_uuid(1))

    with DurableOutbox(db_path, cfg, clock_ms=clock, rng=lambda: 0.5) as outbox:
        outbox.enqueue(evt)

        for bad_ack in (
            "bad",
            {},
            {"event_id": "not-uuid", "accepted": True, "duplicate": False},
            {"event_id": _uuid(1), "accepted": "true", "duplicate": False},
            {"event_id": _uuid(999), "accepted": True, "duplicate": False},  # mismatch
        ):
            res = outbox.flush(lambda _evt, a=bad_ack: a)
            assert res.acknowledged == 0
            assert res.invalid_acks == 1
            assert outbox.get_entry(_uuid(1)) is not None
            clock.advance(1_000)

        # Valid NACK (accepted=False) is NOT counted as invalid ack and does NOT delete
        nack_res = outbox.flush(
            lambda _evt: {"event_id": _uuid(1), "accepted": False, "duplicate": False, "error": "busy"}
        )
        assert nack_res.acknowledged == 0
        assert nack_res.invalid_acks == 0
        assert nack_res.retried == 1
        assert outbox.get_entry(_uuid(1)) is not None
        assert outbox.stats().invalid_ack_count == 5


def test_c08_t02_cap_exhaustion_moves_to_dead_letter(tmp_path: Path) -> None:
    clock = FakeClock()
    db_path = tmp_path / "outbox.sqlite3"
    cfg = OutboxConfig(
        base_delay_ms=100,
        max_delay_ms=400,
        jitter_ratio=0.0,
        max_attempts=3,
    )

    with DurableOutbox(db_path, cfg, clock_ms=clock, rng=lambda: 0.5) as outbox:
        outbox.enqueue(make_detection_fixture(_uuid(1)))

        for _ in range(3):
            outbox.flush(lambda _evt: (_ for _ in ()).throw(RuntimeError("down")))
            clock.advance(1_000)

        entry = outbox.get_entry(_uuid(1))
        assert entry is not None
        assert entry.status == OutboxStatus.DEAD_LETTER
        assert entry.attempts == 3
        assert outbox.stats().dead_letter_count == 1

        # Further flushes do not retry dead-lettered entries
        after = outbox.flush(lambda _evt: pytest.fail("dead-letter should not be sent"))
        assert after.attempted == 0


def test_c08_t02_partial_replay_and_capped_backoff_with_jitter(tmp_path: Path) -> None:
    clock = FakeClock()
    db_path = tmp_path / "outbox.sqlite3"
    cfg = OutboxConfig(
        base_delay_ms=100,
        max_delay_ms=300,
        jitter_ratio=0.2,
    )
    receiver = ReceiverFixture()

    with DurableOutbox(db_path, cfg, clock_ms=clock, rng=lambda: 1.0) as outbox:
        assert outbox.backoff_delay_ms(1) == 120  # 100 * 1.2
        assert outbox.backoff_delay_ms(2) == 240  # 200 * 1.2
        assert outbox.backoff_delay_ms(5) == 300  # capped at max_delay_ms

        outbox.enqueue(make_detection_fixture(_uuid(1)))
        outbox.enqueue(make_detection_fixture(_uuid(2)))

        # Partial replay: e1 succeeds, e2 fails
        p1 = outbox.flush(
            lambda evt: receiver.receive(evt)
            if evt["event_id"] == _uuid(1)
            else (_ for _ in ()).throw(ConnectionError("transient"))
        )
        assert p1.acknowledged == 1
        assert p1.retried == 1
        assert outbox.get_entry(_uuid(1)) is None
        assert outbox.get_entry(_uuid(2)) is not None

        # Recover e2 after backoff
        clock.advance(200)
        p2 = outbox.flush(receiver.receive)
        assert p2.acknowledged == 1
        assert outbox.stats().total_entries == 0
        assert set(receiver.accepted_events.keys()) == {_uuid(1), _uuid(2)}


def test_c08_t03_standalone_cli_runs_without_peers() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "orbit_edge.reliability.outbox"],
        check=True,
        capture_output=True,
        text=True,
    )
    result = json.loads(proc.stdout)
    assert result["core"] == "CORE-08"
    assert result["synthetic"] is True
    assert result["receiver_unique_accepted_ids"] == [_uuid(1), _uuid(2)]
    assert result["dead_letter_ids"] == [_uuid(3)]
    assert result["final_stats"]["duplicate_suppressed_count"] == 1
    assert result["final_stats"]["invalid_ack_count"] == 1


def test_a_record_the_receiver_will_never_accept_is_removed_and_counted(tmp_path: Path) -> None:
    clock = FakeClock()
    with DurableOutbox(tmp_path / "outbox.sqlite3", clock_ms=clock) as outbox:
        for number in (1, 2):
            outbox.enqueue(make_track_fixture(event_id=_uuid(number)))

        def sender(payload: dict[str, Any]) -> dict[str, Any]:
            if payload["event_id"] == _uuid(1):
                raise RefusedForever("wrong owner")
            return {"event_id": payload["event_id"], "accepted": True, "duplicate": False}

        summary = outbox.flush(sender)
        assert (summary.refused, summary.acknowledged, summary.retried) == (1, 1, 0)
        assert outbox.stats().total_entries == 0 and outbox.stats().refused_count == 1


def test_dead_letters_make_room_but_waiting_records_never_do(tmp_path: Path) -> None:
    clock = FakeClock()
    config = OutboxConfig(max_entries=2, max_attempts=1)
    with DurableOutbox(tmp_path / "outbox.sqlite3", config, clock_ms=clock) as outbox:
        outbox.enqueue(make_track_fixture(event_id=_uuid(1)))

        def broken(_payload: dict[str, Any]) -> None:
            raise ConnectionError("down")

        outbox.flush(broken)
        assert outbox.stats().dead_letter_count == 1
        for number in (2, 3):
            assert outbox.enqueue(make_track_fixture(event_id=_uuid(number))).status == "enqueued"
        assert outbox.enqueue(make_track_fixture(event_id=_uuid(4))).status == "rejected"
        assert outbox.stats().pending_count == 2


def test_backoff_starts_after_a_slow_send_finishes(tmp_path: Path) -> None:
    clock = FakeClock()
    config = OutboxConfig(base_delay_ms=500, jitter_ratio=0)
    with DurableOutbox(tmp_path / "outbox.sqlite3", config, clock_ms=clock) as outbox:
        outbox.enqueue(make_track_fixture(event_id=_uuid(1)))

        def slow(_payload: dict[str, Any]) -> None:
            clock.advance(3_000)
            raise TimeoutError

        outbox.flush(slow)
        entry = outbox.get_entry(_uuid(1))
        assert entry is not None and entry.next_attempt_at_ms > clock()
