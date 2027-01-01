"""Single-frame inference orchestration and validated event creation."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock
from time import perf_counter
from uuid import uuid4

from shared.detection import Detection, DetectionEvent

from .detector import Detector
from .video_source import Frame, VideoSource


class FrameQueue:
    """Thread-safe bounded FIFO that drops the oldest frame when full."""

    def __init__(self, capacity: int = 8) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise ValueError("frame queue capacity must be a positive integer")
        self.capacity = capacity
        self._frames: deque[Frame] = deque()
        self._lock = Lock()
        self._dropped_count = 0

    def put(self, frame: Frame) -> bool:
        """Append a frame and return whether an older frame was dropped."""
        with self._lock:
            dropped = len(self._frames) == self.capacity
            if dropped:
                self._frames.popleft()
                self._dropped_count += 1
            self._frames.append(frame)
            return dropped

    def get(self) -> Frame | None:
        """Remove the oldest queued frame, if any."""
        with self._lock:
            return self._frames.popleft() if self._frames else None

    @property
    def pending_count(self) -> int:
        with self._lock:
            return len(self._frames)

    @property
    def dropped_count(self) -> int:
        with self._lock:
            return self._dropped_count


@dataclass(frozen=True)
class PerformanceSnapshot:
    """Aggregate inference observations; FPS is unavailable before a sample."""

    processed_frames: int
    average_inference_ms: float | None
    maximum_inference_ms: float | None
    fps: float | None


class _PerformanceStats:
    def __init__(self) -> None:
        self.processed_frames = 0
        self.total_inference_ms = 0.0
        self.maximum_inference_ms: float | None = None
        self.first_started_at: float | None = None
        self.last_finished_at: float | None = None

    def record(self, started_at: float, finished_at: float) -> None:
        latency_ms = max(0.0, (finished_at - started_at) * 1000)
        self.processed_frames += 1
        self.total_inference_ms += latency_ms
        self.maximum_inference_ms = max(self.maximum_inference_ms or 0.0, latency_ms)
        if self.first_started_at is None:
            self.first_started_at = started_at
        self.last_finished_at = finished_at

    def snapshot(self) -> PerformanceSnapshot:
        average = (
            self.total_inference_ms / self.processed_frames
            if self.processed_frames
            else None
        )
        elapsed = (
            self.last_finished_at - self.first_started_at
            if self.first_started_at is not None and self.last_finished_at is not None
            else 0.0
        )
        fps = self.processed_frames / elapsed if elapsed > 0 else None
        return PerformanceSnapshot(
            processed_frames=self.processed_frames,
            average_inference_ms=average,
            maximum_inference_ms=self.maximum_inference_ms,
            fps=fps,
        )


class InferenceRunner:
    """Runs local detection while keeping capture and detector injectable."""

    def __init__(
        self,
        node_id: str,
        source: VideoSource,
        detector: Detector,
        synthetic: bool = False,
        queue_capacity: int = 8,
        clock: Callable[[], float] = perf_counter,
    ) -> None:
        if not node_id.strip():
            raise ValueError("node_id must not be empty")
        self.node_id = node_id
        self.source = source
        self.detector = detector
        self.synthetic = synthetic
        self.frame_queue = FrameQueue(queue_capacity)
        self._clock = clock
        self._performance = _PerformanceStats()
        self.last_inference_ms: float | None = None
        self.failed_inferences = 0

    @property
    def performance(self) -> PerformanceSnapshot:
        return self._performance.snapshot()

    def capture_next_frame(self) -> Frame | None:
        """Capture and enqueue one frame without running inference."""
        frame = self.source.read()
        if frame is not None:
            self.frame_queue.put(frame)
        return frame

    def infer_next_frame(self) -> DetectionEvent | None:
        """Infer the oldest queued frame, preserving FIFO order."""
        frame = self.frame_queue.get()
        return None if frame is None else self.infer_frame(frame)

    def infer_frame(self, frame: Frame) -> DetectionEvent:
        started = self._clock()
        try:
            raw_detections = self.detector.detect(frame)
            detections = tuple(
                Detection.model_validate(item.model_dump()) for item in raw_detections
                # One empty box must not discard everyone else in the picture.
                if item.bbox_xyxy[0] < item.bbox_xyxy[2] and item.bbox_xyxy[1] < item.bbox_xyxy[3]
            )
            event = DetectionEvent(
                event_id=uuid4(),
                node_id=self.node_id,
                camera_id=frame.camera_id,
                frame_seq=frame.sequence,
                captured_at_ms=frame.captured_at_ms,
                detections=detections,
                synthetic=self.synthetic,
            )
        except Exception:
            finished = self._clock()
            self.last_inference_ms = max(0.0, (finished - started) * 1000)
            self.failed_inferences += 1
            raise
        finished = self._clock()
        self.last_inference_ms = max(0.0, (finished - started) * 1000)
        self._performance.record(started, finished)
        return event

    def next_event(self) -> DetectionEvent | None:
        if self.frame_queue.pending_count == 0 and self.capture_next_frame() is None:
            return None
        return self.infer_next_frame()

    def close(self) -> None:
        self.source.close()
