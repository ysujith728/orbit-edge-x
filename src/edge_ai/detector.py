"""Detector interface and lazy CPU-only YOLO adapter."""

from __future__ import annotations

from typing import Annotated, Protocol

from pydantic import BaseModel, ConfigDict, Field

from .video_source import Frame

Coordinate = Annotated[float, Field(allow_inf_nan=False)]


class RawDetection(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    label: str = Field(min_length=1)
    bbox_xyxy: tuple[Coordinate, Coordinate, Coordinate, Coordinate]
    confidence: float = Field(ge=0.0, le=1.0)
    class_id: int | None = Field(default=None, ge=0)


class Detector(Protocol):
    def detect(self, frame: Frame) -> list[RawDetection]: ...


class YoloDetector:
    """Ultralytics YOLO adapter pinned to the PyTorch CPU execution device."""

    def __init__(self, model: str = "yolo11n.pt", confidence: float = 0.25) -> None:
        if not 0 <= confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "install requirements-edge-ai.txt to use YOLO inference"
            ) from exc
        self._model = YOLO(model)
        self._confidence = confidence

    def detect(self, frame: Frame) -> list[RawDetection]:
        results = self._model.predict(
            frame.pixels, device="cpu", conf=self._confidence, verbose=False
        )
        found: list[RawDetection] = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            for box in boxes:
                class_id = int(box.cls.item())
                found.append(
                    RawDetection(
                        label=str(result.names[class_id]),
                        bbox_xyxy=tuple(float(value) for value in box.xyxy[0].tolist()),
                        confidence=float(box.conf.item()),
                        class_id=class_id,
                    )
                )
        return found
