"""CORE-02 evidence run: real YOLO on the CPU over a local clip.

Drives the merged OpenCV source, bounded queue, YoloDetector and InferenceRunner.
Nothing is mocked. Write outputs outside the repository: they contain footage.

    python -m experiments.core02_real_video --clip CLIP --model yolo11n.pt --output DIR
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import statistics
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from shared.detection import DetectionEvent
from src.edge_ai.detector import YoloDetector
from src.edge_ai.inference import InferenceRunner
from src.edge_ai.video_source import (
    Frame,
    VideoSource,
    VideoSourceUnavailable,
    open_video,
    open_webcam,
)

REPOSITORY = Path(__file__).resolve().parents[1]


class RecordingSource:
    """Pass frames through, keeping the last one and how long the read took."""

    def __init__(self, source: VideoSource) -> None:
        self.source = source
        self.last: Frame | None = None
        self.read_ms = 0.0

    def read(self) -> Frame | None:
        started = perf_counter()
        frame = self.source.read()
        self.read_ms = (perf_counter() - started) * 1000
        if frame is not None:
            self.last = frame
        return frame

    def close(self) -> None:
        self.source.close()


class AlternatingResolution(RecordingSource):
    """Halve every second real frame, so the resolution changes mid-stream."""

    def read(self) -> Frame | None:
        import cv2

        frame = super().read()
        if frame is not None and frame.sequence % 2 == 0:
            frame = Frame(
                cv2.resize(frame.pixels, (frame.width // 2, frame.height // 2)),
                frame.camera_id,
                frame.sequence,
                frame.captured_at_ms,
            )
            self.last = frame
        return frame


def summary(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    return {
        "mean": round(statistics.fmean(ordered), 2),
        "median": round(statistics.median(ordered), 2),
        "p95": round(ordered[max(0, -(-len(ordered) * 95 // 100) - 1)], 2),
        "max": round(ordered[-1], 2),
    }


def check_event(event: DetectionEvent, frame: Frame) -> None:
    """Re-validate the serialized event and require boxes inside the picture."""
    if DetectionEvent.model_validate_json(event.model_dump_json()) != event:
        raise ValueError("event changed across serialization")
    if (event.frame_seq, event.camera_id) != (frame.sequence, frame.camera_id):
        raise ValueError("event does not describe the captured frame")
    for item in event.detections:
        _, _, x2, y2 = item.bbox_xyxy
        if x2 > frame.width + 1 or y2 > frame.height + 1:
            raise ValueError(f"box outside the picture: {item.bbox_xyxy}")


def draw(frame: Frame, event: DetectionEvent) -> object:
    import cv2

    picture = frame.pixels.copy()
    for item in event.detections:
        x1, y1, x2, y2 = (round(value) for value in item.bbox_xyxy)
        cv2.rectangle(picture, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(
            picture,
            f"{item.label} {item.confidence:.2f}",
            (x1, max(16, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 0),
            2,
        )
    return picture


def run_clip(clip: Path, detector: YoloDetector, output: Path) -> dict[str, object]:
    import cv2

    source = RecordingSource(open_video(clip))
    runner = InferenceRunner("core02-evidence", source, detector)
    inference, reads, totals = [], [], []
    labels: Counter[str] = Counter()
    confidences: dict[str, list[float]] = {}
    frames_with_detections, best = 0, None
    size = None
    writer = None
    try:
        with (output / "events.jsonl").open("w", encoding="utf-8") as events:
            while True:
                started = perf_counter()
                event = runner.next_event()
                finished = perf_counter()
                if event is None:
                    break
                frame = source.last
                check_event(event, frame)
                totals.append((finished - started) * 1000)
                reads.append(source.read_ms)
                inference.append(runner.last_inference_ms)
                events.write(event.model_dump_json() + "\n")
                labels.update(item.label for item in event.detections)
                for item in event.detections:
                    confidences.setdefault(item.label, []).append(item.confidence)
                picture = draw(frame, event)
                if writer is None:
                    size = (frame.width, frame.height)
                    writer = cv2.VideoWriter(
                        str(output / "annotated.mp4"),
                        cv2.VideoWriter_fourcc(*"mp4v"),
                        30,
                        size,
                    )
                    if not writer.isOpened():
                        raise RuntimeError("could not write the annotated video")
                writer.write(picture)
                if event.detections:
                    frames_with_detections += 1
                    score = max(item.confidence for item in event.detections)
                    if best is None or score > best[0]:
                        best = (score, event, picture)
    finally:
        runner.close()
        if writer is not None:
            writer.release()
    if not totals:
        raise RuntimeError("the clip contains no readable frames")
    if best is not None:
        cv2.imwrite(str(output / "annotated.jpg"), best[2])
    performance = runner.performance
    return {
        "frames": performance.processed_frames,
        "failed_inferences": runner.failed_inferences,
        "frame_size": size,
        "frames_with_detections": frames_with_detections,
        "detections_by_label": dict(labels),
        "confidence_by_label": {
            label: {"min": round(min(v), 3), "max": round(max(v), 3)}
            for label, v in confidences.items()
        },
        "first_frame_inference_ms": round(inference[0], 2),
        "inference_ms": summary(inference),
        "inference_ms_after_first": summary(inference[1:] or inference),
        "read_ms": summary(reads),
        "capture_to_event_ms": summary(totals),
        "fps_capture_to_event": round(1000 * len(totals) / sum(totals), 2),
        "runner_fps_including_drawing": round(performance.fps, 2),
        "sample_event": best[1].model_dump(mode="json") if best else None,
    }


def run_cases(clip: Path, detector: YoloDetector) -> dict[str, object]:
    source = open_video(clip)
    runner = InferenceRunner("core02-evidence", source, detector, queue_capacity=3)
    try:
        for _ in range(8):
            runner.capture_next_frame()
        kept = []
        while event := runner.infer_next_frame():
            kept.append(event.frame_seq)
        queue = {
            "captured": 8,
            "capacity": 3,
            "dropped": runner.frame_queue.dropped_count,
            "inferred_sequences": kept,
        }
    finally:
        runner.close()

    resized = AlternatingResolution(open_video(clip))
    runner = InferenceRunner("core02-evidence", resized, detector)
    sizes = []
    try:
        for _ in range(6):
            event = runner.next_event()
            if event is None:
                break
            check_event(event, resized.last)
            sizes.append(
                [resized.last.width, resized.last.height, len(event.detections)]
            )
    finally:
        runner.close()

    try:
        open_webcam(99).close()
        webcam = "opened"
    except VideoSourceUnavailable as error:
        webcam = f"VideoSourceUnavailable: {error}"
    return {
        "queue_saturation": queue,
        "changing_resolution_width_height_detections": sizes,
        "unavailable_webcam_index_99": webcam,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clip", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True, help="local weights file")
    parser.add_argument("--confidence", type=float, default=0.4)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(REPOSITORY):
        parser.error("--output must be outside the repository: it receives footage")
    if not args.model.is_file():
        parser.error(f"weights file does not exist: {args.model}")
    output.mkdir(parents=True, exist_ok=True)

    import cv2
    import torch

    detector = YoloDetector(str(args.model), args.confidence)
    clip = run_clip(args.clip, detector, output)
    predictor = detector._model.predictor
    report = {
        "synthetic": False,
        "model": args.model.name,
        "weights_sha256": hashlib.sha256(args.model.read_bytes()).hexdigest(),
        "clip_sha256": hashlib.sha256(args.clip.read_bytes()).hexdigest(),
        "confidence_threshold": args.confidence,
        "image_size": predictor.args.imgsz,
        "device_used": str(predictor.device),
        "accelerator_present": {
            "cuda": torch.cuda.is_available(),
            "mps": torch.backends.mps.is_available(),
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "processor": platform.processor(),
            "torch_threads": torch.get_num_threads(),
            "torch": torch.__version__,
            "ultralytics": version("ultralytics"),
            "opencv": cv2.__version__,
        },
        "clip": clip,
        "cases": run_cases(args.clip, detector),
    }
    text = json.dumps(report, indent=2)
    (output / "report.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
