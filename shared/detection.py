"""Versioned detection event contract shared by edge inference consumers."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

PositiveInt = Annotated[int, Field(gt=0)]
Confidence = Annotated[float, Field(ge=0.0, le=1.0)]
Coordinate = Annotated[float, Field(allow_inf_nan=False)]


class Detection(BaseModel):
    """One object detection with pixel-space ``xyxy`` bounds."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    label: str = Field(min_length=1)
    bbox_xyxy: tuple[Coordinate, Coordinate, Coordinate, Coordinate]
    confidence: Confidence
    class_id: int | None = Field(default=None, ge=0)

    @field_validator("bbox_xyxy")
    @classmethod
    def validate_bbox(
        cls, value: tuple[float, float, float, float]
    ) -> tuple[float, float, float, float]:
        x1, y1, x2, y2 = value
        if x1 < 0 or y1 < 0 or x2 <= x1 or y2 <= y1:
            raise ValueError("bbox_xyxy must be non-negative with positive area")
        return value


class DetectionEvent(BaseModel):
    """Validated CORE-02 event; raw frames remain local to the worker."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: UUID
    node_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    frame_seq: PositiveInt
    captured_at_ms: PositiveInt
    detections: tuple[Detection, ...]
    synthetic: bool = False
    schema_version: Annotated[int, Field(ge=1)] = 1
