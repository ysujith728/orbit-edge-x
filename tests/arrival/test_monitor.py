from uuid import uuid4

import pytest

from orbit_edge.arrival import ArrivalMonitor, ArrivalStatus
from orbit_edge.handover.models import HandoverHint, SourceTrack, TrackEvent


def seen(camera, track, at, label="person"):
    return TrackEvent(
        event_id=uuid4(), node_id=f"node-{camera}", camera_id=camera, timestamp_ms=at,
        local_track_id=track, label=label, bbox=(0.4, 0.4, 0.5, 0.6), synthetic=True,
    )


def waiting(monitor, track="1", at=1_000, label="person"):
    event = seen("a", track, at, label)
    monitor.observe(event)
    hint = HandoverHint(
        hint_id=uuid4(),
        source_track=SourceTrack(node_id="node-a", camera_id="a", local_track_id=track),
        target_camera_id="b", confidence=0.9,
        estimated_arrival_ms=at + 2_000, expires_at_ms=at + 4_000,
    )
    return monitor.expect(hint, event), hint


def live(_):
    return True


def test_arrival_in_time_resolves_without_an_alert():
    monitor = ArrivalMonitor()
    waiting(monitor)
    (result,) = monitor.observe(seen("b", "7", 3_000))
    assert result.status is ArrivalStatus.ARRIVED
    assert monitor.tick(60_000, live) == ()


def test_missing_after_deadline_then_late_arrival():
    monitor = ArrivalMonitor(grace_ms=2_000)
    expected, _ = waiting(monitor)
    assert expected.deadline_ms == 7_000
    assert monitor.tick(7_000, live) == ()
    (missing,) = monitor.tick(7_001, live)
    assert missing.status is ArrivalStatus.MISSING
    assert monitor.tick(8_000, live) == ()
    (late,) = monitor.observe(seen("b", "7", 9_000))
    assert late.status is ArrivalStatus.ARRIVED_LATE
    assert late.arrival_id == missing.arrival_id


def test_camera_down_at_any_point_is_unverifiable_not_missing():
    monitor = ArrivalMonitor()
    waiting(monitor)
    monitor.tick(3_000, lambda _: False)
    (result,) = monitor.tick(9_000, live)
    assert result.status is ArrivalStatus.UNVERIFIABLE


def test_lingering_at_first_camera_postpones_the_deadline():
    monitor = ArrivalMonitor()
    waiting(monitor)
    monitor.observe(seen("a", "1", 6_000))
    assert monitor.tick(9_000, live) == ()
    assert monitor.tick(12_001, live)[0].status is ArrivalStatus.MISSING


def test_other_label_or_existing_track_does_not_count_as_arrival():
    monitor = ArrivalMonitor()
    monitor.observe(seen("b", "old", 500))
    waiting(monitor)
    assert monitor.observe(seen("b", "old", 3_000)) == ()
    assert monitor.observe(seen("b", "dog", 3_000, "dog")) == ()
    assert len(monitor.pending()) == 1


def test_possible_return_is_flagged_but_still_alerts():
    monitor = ArrivalMonitor()
    waiting(monitor)
    (flagged,) = monitor.observe(seen("a", "2", 3_000))
    assert flagged.may_have_returned and flagged.status is ArrivalStatus.PENDING
    assert monitor.tick(9_000, live)[0].status is ArrivalStatus.MISSING


def test_one_arrival_resolves_only_one_of_two_people():
    monitor = ArrivalMonitor()
    first, _ = waiting(monitor, "1", 1_000)
    second, _ = waiting(monitor, "2", 2_000)
    (result,) = monitor.observe(seen("b", "7", 3_500))
    assert result.arrival_id == first.arrival_id
    assert [item.arrival_id for item in monitor.pending()] == [second.arrival_id]


def test_duplicate_hint_and_capacity_are_bounded():
    monitor = ArrivalMonitor(limit=1)
    _, hint = waiting(monitor)
    assert monitor.expect(hint, seen("a", "1", 1_000)) is None
    assert waiting(monitor, "2")[0] is None
    assert monitor.rejected == 1


def test_missed_entries_are_forgotten_after_the_late_window():
    monitor = ArrivalMonitor(limit=1, late_window_ms=1_000)
    waiting(monitor)
    monitor.tick(8_000, live)
    monitor.tick(9_000, live)
    assert waiting(monitor, "2", 10_000)[0] is not None


def test_invalid_limits():
    with pytest.raises(ValueError):
        ArrivalMonitor(limit=0)


def test_one_person_lingering_at_the_exit_is_expected_only_once():
    monitor = ArrivalMonitor()
    first, _ = waiting(monitor, "1", 1_000)
    again, _ = waiting(monitor, "1", 4_000)
    assert first is not None and again is None
    assert len(monitor.pending()) == 1
    (arrived,) = monitor.observe(seen("b", "7", 6_000))
    assert arrived.status is ArrivalStatus.ARRIVED
    assert monitor.tick(60_000, live) == ()


def test_an_on_time_record_delivered_after_the_alert_still_resolves_it():
    monitor = ArrivalMonitor(grace_ms=0)
    waiting(monitor)
    (missing,) = monitor.tick(9_000, live)
    assert missing.status is ArrivalStatus.MISSING
    (late,) = monitor.observe(seen("b", "7", 3_000))
    assert late.status is ArrivalStatus.ARRIVED_LATE and late.arrival_id == missing.arrival_id
