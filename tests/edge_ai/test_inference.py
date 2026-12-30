from __future__ import annotations

from unittest.mock import Mock

import pytest

from shared.detection import Detection, DetectionEvent
from src.edge_ai.detector import RawDetection
from src.edge_ai.inference import FrameQueue, InferenceRunner
from src.edge_ai.video_source import Frame


def frame(sequence: int = 1, shape: tuple[int, int] = (20, 30)) -> Frame:
    class Pixels:
        ndim = 3

        def __init__(self, height: int, width: int) -> None:
            self.shape = (height, width, 3)

    return Frame(Pixels(*shape), "cam-1", sequence, 1_700_000_000_000)


def test_inference_emits_validated_event_and_tracks_changing_resolution() -> None:
    source = Mock()
    source.read.side_effect = [frame(), frame(2, (40, 60)), None]
    detector = Mock()
    detector.detect.return_value = [
        RawDetection(
            label="person", bbox_xyxy=(1, 2, 10, 18), confidence=0.9, class_id=0
        )
    ]
    runner = InferenceRunner("node-a", source, detector)

    first = runner.next_event()
    second = runner.next_event()

    assert isinstance(first, DetectionEvent)
    assert first.frame_seq == 1 and first.camera_id == "cam-1"
    assert first.captured_at_ms == 1_700_000_000_000
    assert first.detections[0].label == "person"
    assert first.detections[0].confidence == pytest.approx(0.9)
    assert second is not None and second.frame_seq == 2
    assert runner.next_event() is None
    assert runner.last_inference_ms is not None
    assert runner.last_inference_ms >= 0
    runner.close()
    source.close.assert_called_once_with()


def test_inference_marks_synthetic_fixture_events() -> None:
    detector = Mock()
    detector.detect.return_value = []
    runner = InferenceRunner("node-a", Mock(), detector, synthetic=True)
    event = runner.infer_frame(frame())
    assert event.synthetic is True


def test_bounded_queue_drops_oldest_and_keeps_remaining_frame_order() -> None:
    source = Mock()
    source.read.side_effect = [frame(1), frame(2), frame(3)]
    detector = Mock()
    detector.detect.return_value = []
    runner = InferenceRunner("node-a", source, detector, queue_capacity=2)

    runner.capture_next_frame()
    runner.capture_next_frame()
    runner.capture_next_frame()

    assert runner.frame_queue.capacity == 2
    assert runner.frame_queue.pending_count == 2
    assert runner.frame_queue.dropped_count == 1
    assert runner.infer_next_frame().frame_seq == 2
    assert runner.infer_next_frame().frame_seq == 3
    assert runner.infer_next_frame() is None


@pytest.mark.parametrize("capacity", [0, -1, True])
def test_frame_queue_rejects_invalid_capacity(capacity: int) -> None:
    with pytest.raises(ValueError):
        FrameQueue(capacity)


def test_performance_reports_latency_average_maximum_and_fps() -> None:
    times = iter([10.0, 10.1, 10.2, 10.5])
    detector = Mock()
    detector.detect.return_value = []
    runner = InferenceRunner("node-a", Mock(), detector, clock=lambda: next(times))

    runner.infer_frame(frame(1))
    runner.infer_frame(frame(2))

    assert runner.last_inference_ms == pytest.approx(300)
    assert runner.performance.processed_frames == 2
    assert runner.performance.average_inference_ms == pytest.approx(200)
    assert runner.performance.maximum_inference_ms == pytest.approx(300)
    assert runner.performance.fps == pytest.approx(4)


def test_failed_inference_records_failure_and_latency_then_propagates() -> None:
    times = iter([2.0, 2.125])
    detector = Mock()
    detector.detect.side_effect = RuntimeError("model unavailable")
    runner = InferenceRunner("node-a", Mock(), detector, clock=lambda: next(times))

    with pytest.raises(RuntimeError, match="model unavailable"):
        runner.infer_frame(frame())

    assert runner.failed_inferences == 1
    assert runner.last_inference_ms == pytest.approx(125)
    assert runner.performance.processed_frames == 0


def test_yolo_adapter_requests_cpu_and_maps_detection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import sys
    from types import SimpleNamespace

    from src.edge_ai.detector import YoloDetector

    class Tensor:
        def __init__(self, value: object) -> None:
            self.value = value

        def item(self) -> object:
            return self.value

        def tolist(self) -> object:
            return self.value

    class Box:
        def __init__(self) -> None:
            self.cls = Tensor(0)
            self.conf = Tensor(0.85)
            self.xyxy = [Tensor([1, 2, 10, 18])]

    calls: list[dict[str, object]] = []

    class FakeModel:
        def predict(self, pixels: object, **kwargs: object) -> list[object]:
            calls.append(kwargs)
            return [SimpleNamespace(boxes=[Box()], names={0: "person"})]

    class FakeYOLO:
        def __init__(self, model: str) -> None:
            assert model == "fixture.pt"

        def predict(self, *args: object, **kwargs: object) -> list[object]:
            return FakeModel().predict(*args, **kwargs)

    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=FakeYOLO))
    detections = YoloDetector("fixture.pt").detect(frame())

    assert calls[0]["device"] == "cpu"
    assert len(detections) == 1
    assert detections[0].label == "person"
    assert detections[0].bbox_xyxy == (1, 2, 10, 18)
    assert detections[0].confidence == pytest.approx(0.85)


@pytest.mark.parametrize(
    "payload",
    [
        {"label": "", "bbox_xyxy": (0, 0, 1, 1), "confidence": 0.5},
        {"label": "person", "bbox_xyxy": (2, 2, 1, 4), "confidence": 0.5},
        {"label": "person", "bbox_xyxy": (0, 0, 1, 1), "confidence": 1.1},
    ],
)
def test_detection_contract_rejects_invalid_metadata(
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValueError):
        Detection.model_validate(payload)


def test_event_contract_rejects_unsupported_extra_fields() -> None:
    with pytest.raises(ValueError):
        DetectionEvent.model_validate(
            {
                "event_id": "e53ea780-64aa-4f6a-a13c-c8d7ed897b5c",
                "node_id": "node-a",
                "camera_id": "cam-1",
                "frame_seq": 1,
                "captured_at_ms": 1,
                "detections": [],
                "schema_version": 1,
                "unexpected": True,
            }
        )
