"""Deterministic per-camera tracking using box overlap and predicted centres."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import hypot, isfinite
from typing import Annotated
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from orbit_edge.handover.models import Identifier, TrackEvent
from shared.detection import Detection, DetectionEvent

PositiveInt = Annotated[int, Field(strict=True, gt=0)]
Timestamp = Annotated[int, Field(strict=True, ge=0)]
SourceId = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)
]


class DetectionFrame(BaseModel):
    """One detection batch plus image dimensions needed for normalization."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    node_id: Identifier
    camera_id: Identifier
    frame_seq: PositiveInt
    timestamp_ms: Timestamp
    width: PositiveInt
    height: PositiveInt
    source_id: SourceId = "default"
    detections: tuple[Detection, ...]
    synthetic: bool = True

    @model_validator(mode="after")
    def detections_fit_frame(self) -> DetectionFrame:
        for detection in self.detections:
            _, _, x2, y2 = detection.bbox_xyxy
            if x2 > self.width or y2 > self.height:
                raise ValueError("detection bbox must fit within frame dimensions")
        return self

    @classmethod
    def from_detection_event(
        cls,
        event: DetectionEvent,
        *,
        width: int,
        height: int,
        source_id: str = "default",
    ) -> DetectionFrame:
        """Adapt CORE-02 pixel boxes with frame dimensions into tracking input."""
        if event.schema_version != 1:
            raise ValueError(
                f"unsupported detection schema version: {event.schema_version}"
            )
        return cls(
            node_id=event.node_id,
            camera_id=event.camera_id,
            frame_seq=event.frame_seq,
            timestamp_ms=event.captured_at_ms,
            width=width,
            height=height,
            source_id=source_id,
            detections=event.detections,
            synthetic=event.synthetic,
        )


@dataclass(frozen=True)
class TrackExit:
    """Lifecycle record emitted when a local track stops being active."""

    node_id: str
    camera_id: str
    local_track_id: str
    label: str
    last_seen_ms: int
    ended_at_ms: int
    missed_frames: int
    reason: str


@dataclass(frozen=True)
class TrackingResult:
    """Track events and exits produced for one input frame."""

    frame_seq: int
    timestamp_ms: int
    events: tuple[TrackEvent, ...]
    exits: tuple[TrackExit, ...]


class StaleFrameError(ValueError):
    """Raised when frame identity or time would move camera state backwards."""


@dataclass
class _Track:
    local_track_id: str
    label: str
    bbox: tuple[float, float, float, float]
    last_seen_ms: int
    last_frame_seq: int
    velocity_x_per_ms: float = 0.0
    velocity_y_per_ms: float = 0.0

    def predict(self, timestamp_ms: int) -> tuple[float, float, float, float]:
        elapsed = max(0, timestamp_ms - self.last_seen_ms)
        dx = self.velocity_x_per_ms * elapsed
        dy = self.velocity_y_per_ms * elapsed
        x1, y1, x2, y2 = self.bbox
        return (x1 + dx, y1 + dy, x2 + dx, y2 + dy)


@dataclass
class _CameraState:
    source_id: str
    last_frame_seq: int
    last_timestamp_ms: int
    next_track_number: int = 1
    tracks: dict[str, _Track] = field(default_factory=dict)


def _center(box: tuple[float, float, float, float]) -> tuple[float, float]:
    x1, y1, x2, y2 = box
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def _iou(
    left: tuple[float, float, float, float],
    right: tuple[float, float, float, float],
) -> float:
    x1 = max(left[0], right[0])
    y1 = max(left[1], right[1])
    x2 = min(left[2], right[2])
    y2 = min(left[3], right[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if intersection == 0:
        return 0.0
    left_area = (left[2] - left[0]) * (left[3] - left[1])
    right_area = (right[2] - right[0]) * (right[3] - right[1])
    return intersection / (left_area + right_area - intersection)


class LocalTracker:
    """Track detections independently per node/camera using deterministic greedy matching."""

    def __init__(
        self,
        *,
        iou_threshold: float = 0.05,
        max_centroid_distance: float = 0.18,
        max_missed_frames: int = 2,
        max_age_ms: int = 2_000,
        motion_alpha: float = 0.5,
    ) -> None:
        if not 0 <= iou_threshold <= 1:
            raise ValueError("iou_threshold must be between 0 and 1")
        if (
            isinstance(max_centroid_distance, bool)
            or not isinstance(max_centroid_distance, (int, float))
            or not isfinite(max_centroid_distance)
            or max_centroid_distance <= 0
        ):
            raise ValueError("max_centroid_distance must be positive")
        if (
            isinstance(max_missed_frames, bool)
            or not isinstance(max_missed_frames, int)
            or max_missed_frames < 0
        ):
            raise ValueError("max_missed_frames must be non-negative")
        if (
            isinstance(max_age_ms, bool)
            or not isinstance(max_age_ms, int)
            or max_age_ms <= 0
        ):
            raise ValueError("max_age_ms must be positive")
        if not 0 < motion_alpha <= 1:
            raise ValueError("motion_alpha must be in (0, 1]")
        self.iou_threshold = iou_threshold
        self.max_centroid_distance = max_centroid_distance
        self.max_missed_frames = max_missed_frames
        self.max_age_ms = max_age_ms
        self.motion_alpha = motion_alpha
        self._cameras: dict[tuple[str, str], _CameraState] = {}

    def update(self, frame: DetectionFrame | dict[str, object]) -> TrackingResult:
        """Associate one frame and return schema-compatible TrackEvents and exits."""
        validated = DetectionFrame.model_validate(frame)
        key = (validated.node_id, validated.camera_id)
        state = self._cameras.get(key)
        exits: list[TrackExit] = []

        if state is not None and state.source_id != validated.source_id:
            exits.extend(
                self._exit_all(key, state, validated.timestamp_ms, "source_restart")
            )
            state = None
        elif state is not None and (
            validated.frame_seq <= state.last_frame_seq
            or validated.timestamp_ms < state.last_timestamp_ms
        ):
            raise StaleFrameError(
                f"stale frame for {validated.camera_id}: sequence/time did not advance"
            )

        if state is None:
            state = _CameraState(
                source_id=validated.source_id,
                last_frame_seq=0,
                last_timestamp_ms=validated.timestamp_ms,
            )

        # Expire tracks before matching if they exceeded age or already missed too
        # many intermediate frames. A detection on this frame cannot revive them.
        for track_id, track in tuple(state.tracks.items()):
            skipped = max(0, validated.frame_seq - track.last_frame_seq - 1)
            if validated.timestamp_ms - track.last_seen_ms > self.max_age_ms:
                exits.append(
                    self._make_exit(
                        key, track, validated.timestamp_ms, skipped, "max_age"
                    )
                )
                del state.tracks[track_id]
            elif skipped > self.max_missed_frames:
                exits.append(
                    self._make_exit(
                        key, track, validated.timestamp_ms, skipped, "missed_frames"
                    )
                )
                del state.tracks[track_id]

        pixel_boxes = [
            (
                detection.bbox_xyxy[0] / validated.width,
                detection.bbox_xyxy[1] / validated.height,
                detection.bbox_xyxy[2] / validated.width,
                detection.bbox_xyxy[3] / validated.height,
            )
            for detection in validated.detections
        ]
        assignments = self._associate(state, validated, pixel_boxes)
        matched_detection_indexes = set(assignments.values())
        events: list[TrackEvent | None] = [None] * len(validated.detections)

        for track_id, detection_index in assignments.items():
            track = state.tracks[track_id]
            detection = validated.detections[detection_index]
            box = pixel_boxes[detection_index]
            old_x, old_y = _center(track.bbox)
            new_x, new_y = _center(box)
            elapsed_ms = validated.timestamp_ms - track.last_seen_ms
            if elapsed_ms > 0:
                measured_x = (new_x - old_x) / elapsed_ms
                measured_y = (new_y - old_y) / elapsed_ms
                alpha = self.motion_alpha
                track.velocity_x_per_ms = (
                    alpha * measured_x + (1 - alpha) * track.velocity_x_per_ms
                )
                track.velocity_y_per_ms = (
                    alpha * measured_y + (1 - alpha) * track.velocity_y_per_ms
                )
            track.bbox = box
            track.last_seen_ms = validated.timestamp_ms
            track.last_frame_seq = validated.frame_seq
            events[detection_index] = self._make_event(
                validated, detection, box, track.local_track_id
            )

        for detection_index, detection in enumerate(validated.detections):
            if detection_index in matched_detection_indexes:
                continue
            track_id = f"t{state.next_track_number:06d}"
            state.next_track_number += 1
            track = _Track(
                local_track_id=track_id,
                label=detection.label,
                bbox=pixel_boxes[detection_index],
                last_seen_ms=validated.timestamp_ms,
                last_frame_seq=validated.frame_seq,
            )
            state.tracks[track_id] = track
            events[detection_index] = self._make_event(
                validated, detection, track.bbox, track.local_track_id
            )

        for track_id, track in tuple(state.tracks.items()):
            if track_id in assignments:
                continue
            missed = validated.frame_seq - track.last_frame_seq
            age = validated.timestamp_ms - track.last_seen_ms
            if missed > self.max_missed_frames or age > self.max_age_ms:
                reason = "max_age" if age > self.max_age_ms else "missed_frames"
                exits.append(
                    self._make_exit(key, track, validated.timestamp_ms, missed, reason)
                )
                del state.tracks[track_id]

        state.last_frame_seq = validated.frame_seq
        state.last_timestamp_ms = validated.timestamp_ms
        self._cameras[key] = state
        return TrackingResult(
            frame_seq=validated.frame_seq,
            timestamp_ms=validated.timestamp_ms,
            events=tuple(event for event in events if event is not None),
            exits=tuple(exits),
        )

    def reset_camera(
        self, node_id: str, camera_id: str, timestamp_ms: int
    ) -> tuple[TrackExit, ...]:
        """End active tracks and clear one camera's IDs/state."""
        state = self._cameras.pop((node_id, camera_id), None)
        if state is None:
            return ()
        return tuple(
            self._exit_all((node_id, camera_id), state, timestamp_ms, "source_restart")
        )

    def active_track_ids(self, node_id: str, camera_id: str) -> tuple[str, ...]:
        """Return active IDs in stable order for inspection and tests."""
        state = self._cameras.get((node_id, camera_id))
        return () if state is None else tuple(sorted(state.tracks))

    def _associate(
        self,
        state: _CameraState,
        frame: DetectionFrame,
        boxes: list[tuple[float, float, float, float]],
    ) -> dict[str, int]:
        candidates: list[tuple[float, str, int]] = []
        for track_id, track in state.tracks.items():
            predicted = track.predict(frame.timestamp_ms)
            predicted_center = _center(predicted)
            for index, detection in enumerate(frame.detections):
                if detection.label != track.label:
                    continue
                overlap = _iou(predicted, boxes[index])
                detected_center = _center(boxes[index])
                distance = hypot(
                    predicted_center[0] - detected_center[0],
                    predicted_center[1] - detected_center[1],
                )
                if not (
                    (overlap > 0 and overlap >= self.iou_threshold)
                    or distance <= self.max_centroid_distance
                ):
                    continue
                normalized_distance = min(distance / self.max_centroid_distance, 1.0)
                cost = 0.65 * (1 - overlap) + 0.35 * normalized_distance
                candidates.append((cost, track_id, index))

        assignments: dict[str, int] = {}
        used_detections: set[int] = set()
        for _, track_id, detection_index in sorted(candidates):
            if track_id in assignments or detection_index in used_detections:
                continue
            assignments[track_id] = detection_index
            used_detections.add(detection_index)
        return assignments

    @staticmethod
    def _make_event(
        frame: DetectionFrame,
        detection: Detection,
        bbox: tuple[float, float, float, float],
        local_track_id: str,
    ) -> TrackEvent:
        return TrackEvent(
            event_id=uuid4(),
            node_id=frame.node_id,
            camera_id=frame.camera_id,
            timestamp_ms=frame.timestamp_ms,
            local_track_id=local_track_id,
            label=detection.label,
            bbox=bbox,
            synthetic=frame.synthetic,
        )

    @staticmethod
    def _make_exit(
        key: tuple[str, str], track: _Track, timestamp_ms: int, missed: int, reason: str
    ) -> TrackExit:
        return TrackExit(
            node_id=key[0],
            camera_id=key[1],
            local_track_id=track.local_track_id,
            label=track.label,
            last_seen_ms=track.last_seen_ms,
            ended_at_ms=timestamp_ms,
            missed_frames=missed,
            reason=reason,
        )

    @classmethod
    def _exit_all(
        cls,
        key: tuple[str, str],
        state: _CameraState,
        timestamp_ms: int,
        reason: str,
    ) -> list[TrackExit]:
        return [
            cls._make_exit(key, track, timestamp_ms, 0, reason)
            for _, track in sorted(state.tracks.items())
        ]
