from uuid import uuid4

import pytest
from pydantic import ValidationError

from orbit_edge.analytics.tracking import (
    DetectionFrame,
    LabeledAssignment,
    LocalTracker,
    StaleFrameError,
    evaluate_crossing_fixture,
    measure_id_switches,
)
from orbit_edge.handover import CameraEdge, HandoverPredictor, Topology, TrackEvent
from orbit_edge.handover.models import Direction, Rect
from shared.detection import Detection, DetectionEvent


def detection(x1: float, x2: float, *, label: str = "person") -> Detection:
    return Detection(label=label, bbox_xyxy=(x1, 20, x2, 80), confidence=0.9)


def frame(
    sequence: int,
    timestamp: int,
    detections: tuple[Detection, ...] = (),
    *,
    camera: str = "camera-a",
    source: str = "source-1",
    width: int = 100,
    height: int = 100,
) -> DetectionFrame:
    return DetectionFrame(
        node_id="node-1",
        camera_id=camera,
        frame_seq=sequence,
        timestamp_ms=timestamp,
        width=width,
        height=height,
        source_id=source,
        detections=detections,
        synthetic=True,
    )


def test_single_object_motion_and_normalized_track_event():
    tracker = LocalTracker()
    first = tracker.update(frame(1, 100, (detection(10, 30),))).events[0]
    second = tracker.update(frame(2, 200, (detection(20, 40),))).events[0]
    assert first.local_track_id == second.local_track_id == "t000001"
    assert second.bbox == (0.2, 0.2, 0.4, 0.8)
    assert second.timestamp_ms == 200
    assert second.camera_id == "camera-a"
    assert second.schema_version == 1
    assert second.synthetic is True
    assert TrackEvent.model_validate(second.model_dump()) == second


def test_multiple_objects_are_independently_matched():
    tracker = LocalTracker()
    first = tracker.update(frame(1, 100, (detection(10, 25), detection(70, 85))))
    second = tracker.update(frame(2, 200, (detection(15, 30), detection(65, 80))))
    assert [event.local_track_id for event in first.events] == ["t000001", "t000002"]
    assert [event.local_track_id for event in second.events] == ["t000001", "t000002"]


def test_crossing_fixture_preserves_labeled_ids_and_measures_switches():
    report = evaluate_crossing_fixture()
    assert report.observations == 10
    assert report.transitions == 8
    assert report.id_switches == 0
    assert report.switch_rate == 0


def test_missed_detection_recovers_same_track_with_motion_prediction():
    tracker = LocalTracker(max_missed_frames=2)
    first = tracker.update(frame(1, 100, (detection(10, 30),))).events[0]
    tracker.update(frame(2, 200, (detection(20, 40),)))
    tracker.update(frame(3, 300))
    recovered = tracker.update(frame(4, 400, (detection(40, 60),))).events[0]
    assert recovered.local_track_id == first.local_track_id
    assert tracker.active_track_ids("node-1", "camera-a") == (first.local_track_id,)


def test_track_expires_and_emits_exit():
    tracker = LocalTracker(max_missed_frames=1)
    tracker.update(frame(1, 100, (detection(10, 30),)))
    assert tracker.update(frame(2, 200)).exits == ()
    result = tracker.update(frame(3, 300))
    assert len(result.exits) == 1
    assert result.exits[0].local_track_id == "t000001"
    assert result.exits[0].reason == "missed_frames"
    assert result.exits[0].missed_frames == 2


def test_track_expires_by_age_even_when_frame_gap_is_small():
    tracker = LocalTracker(max_missed_frames=5, max_age_ms=150)
    tracker.update(frame(1, 100, (detection(10, 30),)))
    result = tracker.update(frame(2, 300, (detection(15, 35),)))
    assert result.exits[0].reason == "max_age"
    assert result.events[0].local_track_id == "t000002"


def test_stale_sequence_and_timestamp_are_rejected_without_state_change():
    tracker = LocalTracker()
    current = tracker.update(frame(2, 200, (detection(10, 30),))).events[0]
    with pytest.raises(StaleFrameError):
        tracker.update(frame(2, 300, (detection(40, 60),)))
    with pytest.raises(StaleFrameError):
        tracker.update(frame(3, 150, (detection(40, 60),)))
    following = tracker.update(frame(3, 300, (detection(15, 35),))).events[0]
    assert following.local_track_id == current.local_track_id


def test_invalid_frame_metadata_is_rejected_without_state_change():
    tracker = LocalTracker()
    original = frame(1, 100, (detection(10, 30),))
    tracker.update(original)
    payload = original.model_dump()
    payload["frame_seq"] = 2
    payload["timestamp_ms"] = 200
    payload["detections"] = (detection(90, 110),)
    with pytest.raises(ValidationError):
        tracker.update(payload)
    assert (
        tracker.update(frame(2, 200, (detection(15, 35),))).events[0].local_track_id
        == "t000001"
    )


def test_camera_state_isolation():
    tracker = LocalTracker()
    a = tracker.update(frame(1, 100, (detection(10, 30),), camera="a")).events[0]
    b = tracker.update(frame(1, 100, (detection(10, 30),), camera="b")).events[0]
    assert a.local_track_id == b.local_track_id == "t000001"
    assert tracker.active_track_ids("node-1", "a") == ("t000001",)
    assert tracker.active_track_ids("node-1", "b") == ("t000001",)


def test_source_restart_emits_exit_and_resets_ids():
    tracker = LocalTracker()
    tracker.update(frame(1, 100, (detection(10, 30),)))
    restarted = tracker.update(frame(1, 50, (detection(60, 80),), source="source-2"))
    assert restarted.exits[0].reason == "source_restart"
    assert restarted.events[0].local_track_id == "t000001"


def test_ambiguous_matches_are_deterministic_and_one_to_one():
    tracker = LocalTracker(iou_threshold=0, max_centroid_distance=1)
    tracker.update(frame(1, 100, (detection(10, 20), detection(10, 20))))
    result = tracker.update(frame(2, 200, (detection(10, 20),)))
    assert len(result.events) == 1
    assert result.events[0].local_track_id == "t000001"
    assert tracker.active_track_ids("node-1", "camera-a") == ("t000001", "t000002")


def test_detection_event_adapter_and_unsupported_version():
    event = DetectionEvent(
        event_id=uuid4(),
        node_id="node-1",
        camera_id="camera-a",
        frame_seq=1,
        captured_at_ms=123,
        detections=(detection(10, 30),),
        synthetic=True,
    )
    converted = DetectionFrame.from_detection_event(
        event, width=100, height=100, source_id="clip-1"
    )
    assert converted.timestamp_ms == 123
    assert converted.source_id == "clip-1"
    with pytest.raises(ValueError, match="unsupported detection schema"):
        DetectionFrame.from_detection_event(
            event.model_copy(update={"schema_version": 2}), width=100, height=100
        )


def test_generated_event_is_consumable_by_handover_predictor():
    tracker = LocalTracker()
    edge = CameraEdge(
        source_camera_id="camera-a",
        target_camera_id="camera-b",
        exit_zone=Rect(x1=0.75, y1=0.1, x2=1.0, y2=0.9),
        direction=Direction.RIGHT,
        transit_min_ms=100,
        transit_max_ms=10_000,
    )
    predictor = HandoverPredictor(Topology(edges=(edge,)), clock_ms=lambda: 200)
    first = tracker.update(frame(1, 100, (detection(60, 80),))).events[0]
    second = tracker.update(frame(2, 200, (detection(75, 95),))).events[0]
    assert predictor.consume(first).status == "tracking"
    assert predictor.consume(second).status == "hint"


def test_id_switch_metric_counts_changes_by_identity_and_camera():
    report = measure_id_switches(
        (
            LabeledAssignment("a", "gt-1", "t1"),
            LabeledAssignment("a", "gt-1", "t1"),
            LabeledAssignment("a", "gt-1", "t2"),
            LabeledAssignment("b", "gt-1", "t1"),
        )
    )
    assert (report.observations, report.transitions, report.id_switches) == (4, 2, 1)
    assert report.switch_rate == 0.5
