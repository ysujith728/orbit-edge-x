"""Single-frame inference orchestration and validated event creation."""

from __future__ import annotations

from time import perf_counter
from uuid import uuid4

from shared.detection import Detection, DetectionEvent

from .detector import Detector
from .video_source import Frame, VideoSource


class InferenceRunner:
    """Runs local detection while keeping capture and detector injectable."""

    def __init__(
        self,
        node_id: str,
        source: VideoSource,
        detector: Detector,
        synthetic: bool = False,
    ) -> None:
        if not node_id.strip():
            raise ValueError("node_id must not be empty")
        self.node_id = node_id
        self.source = source
        self.detector = detector
        self.synthetic = synthetic
        self.last_inference_ms: float | None = None

    def infer_frame(self, frame: Frame) -> DetectionEvent:
        started = perf_counter()
        raw_detections = self.detector.detect(frame)
        self.last_inference_ms = (perf_counter() - started) * 1000
        detections = tuple(
            Detection.model_validate(item.model_dump()) for item in raw_detections
        )
        return DetectionEvent(
            event_id=uuid4(),
            node_id=self.node_id,
            camera_id=frame.camera_id,
            frame_seq=frame.sequence,
            captured_at_ms=frame.captured_at_ms,
            detections=detections,
            synthetic=self.synthetic,
        )

    def next_event(self) -> DetectionEvent | None:
        frame = self.source.read()
        return None if frame is None else self.infer_frame(frame)

    def close(self) -> None:
        self.source.close()
