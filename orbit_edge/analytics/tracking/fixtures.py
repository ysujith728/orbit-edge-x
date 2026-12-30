"""Small deterministic labeled fixtures for standalone tracker verification."""

from __future__ import annotations

from dataclasses import dataclass

from shared.detection import Detection

from .metrics import IDSwitchReport, LabeledAssignment, measure_id_switches
from .tracker import DetectionFrame, LocalTracker


@dataclass(frozen=True)
class LabeledFrame:
    frame: DetectionFrame
    ground_truth_ids: tuple[str, ...]


def crossing_fixture() -> tuple[LabeledFrame, ...]:
    """Return four synthetic frames with two same-class objects crossing."""
    centers = ((200, 800), (350, 650), (480, 520), (620, 380), (780, 220))
    frames = []
    for sequence, (left_center, right_center) in enumerate(centers, start=1):
        detections = tuple(
            Detection(
                label="person",
                bbox_xyxy=(center - 60, 400, center + 60, 600),
                confidence=0.9,
            )
            for center in (left_center, right_center)
        )
        frames.append(
            LabeledFrame(
                frame=DetectionFrame(
                    node_id="fixture-node",
                    camera_id="fixture-camera",
                    frame_seq=sequence,
                    timestamp_ms=sequence * 100,
                    width=1000,
                    height=1000,
                    source_id="crossing-fixture-v1",
                    detections=detections,
                    synthetic=True,
                ),
                ground_truth_ids=("person-left", "person-right"),
            )
        )
    return tuple(frames)


def evaluate_crossing_fixture() -> IDSwitchReport:
    """Run the tracker against the labeled two-object crossing sequence."""
    tracker = LocalTracker()
    assignments: list[LabeledAssignment] = []
    for labeled_frame in crossing_fixture():
        result = tracker.update(labeled_frame.frame)
        for ground_truth_id, event in zip(
            labeled_frame.ground_truth_ids, result.events, strict=True
        ):
            assignments.append(
                LabeledAssignment(
                    camera_id=event.camera_id,
                    ground_truth_id=ground_truth_id,
                    local_track_id=event.local_track_id,
                )
            )
    return measure_id_switches(assignments)
