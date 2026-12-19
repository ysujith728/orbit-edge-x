"""Version-one track and handover contracts (normalized bounding boxes)."""

from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[str, StringConstraints(min_length=1, max_length=128, pattern=r"^[^/+#\s\x00]+$")]
Coordinate = Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)]
Timestamp = Annotated[int, Field(strict=True, ge=0)]
Version = Annotated[int, Field(strict=True, ge=1, le=1)]


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")


class Rect(Contract):
    x1: Coordinate
    y1: Coordinate
    x2: Coordinate
    y2: Coordinate

    @model_validator(mode="after")
    def ordered(self):
        if self.x1 >= self.x2 or self.y1 >= self.y2:
            raise ValueError("rectangle must have positive width and height")
        return self

    def contains(self, center: tuple[float, float]) -> bool:
        x, y = center
        return self.x1 <= x <= self.x2 and self.y1 <= y <= self.y2


class Direction(StrEnum):
    RIGHT = "right"
    LEFT = "left"
    UP = "up"
    DOWN = "down"

    def vector(self) -> tuple[float, float]:
        return {
            Direction.RIGHT: (1.0, 0.0),
            Direction.LEFT: (-1.0, 0.0),
            Direction.UP: (0.0, -1.0),
            Direction.DOWN: (0.0, 1.0),
        }[self]


class CameraEdge(Contract):
    source_camera_id: Identifier
    target_camera_id: Identifier
    exit_zone: Rect
    direction: Direction
    transit_min_ms: Annotated[int, Field(strict=True, gt=0)]
    transit_max_ms: Annotated[int, Field(strict=True, gt=0)]
    reference_speed: Annotated[float, Field(strict=True, gt=0, allow_inf_nan=False)] = 0.2
    transition_count: Annotated[int, Field(strict=True, ge=0)] = 0

    @model_validator(mode="after")
    def valid_route(self):
        if self.source_camera_id == self.target_camera_id:
            raise ValueError("handover requires two cameras")
        if self.transit_min_ms > self.transit_max_ms:
            raise ValueError("invalid transit interval")
        return self


class Topology(Contract):
    edges: tuple[CameraEdge, ...] = Field(max_length=1024)

    @model_validator(mode="after")
    def unique_routes(self):
        routes = {(edge.source_camera_id, edge.target_camera_id) for edge in self.edges}
        if len(routes) != len(self.edges):
            raise ValueError("duplicate directed camera route")
        return self


class TrackEvent(Contract):
    event_id: UUID
    node_id: Identifier
    camera_id: Identifier
    timestamp_ms: Timestamp
    local_track_id: Identifier
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
    bbox: tuple[Coordinate, Coordinate, Coordinate, Coordinate]
    synthetic: Annotated[bool, Field(strict=True)]
    schema_version: Version = 1

    @model_validator(mode="after")
    def valid_bbox(self):
        x1, y1, x2, y2 = self.bbox
        if x1 >= x2 or y1 >= y2:
            raise ValueError("bounding box must have positive width and height")
        return self

    @property
    def center(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)

    @property
    def track_key(self) -> tuple[str, str, str]:
        return (self.node_id, self.camera_id, self.local_track_id)


class SourceTrack(Contract):
    node_id: Identifier
    camera_id: Identifier
    local_track_id: Identifier


class HandoverHint(Contract):
    hint_id: UUID
    source_track: SourceTrack
    target_camera_id: Identifier
    confidence: Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)]
    estimated_arrival_ms: Timestamp
    expires_at_ms: Timestamp

    @model_validator(mode="after")
    def valid_hint(self):
        if self.source_track.camera_id == self.target_camera_id:
            raise ValueError("handover must target another camera")
        if self.estimated_arrival_ms > self.expires_at_ms:
            raise ValueError("handover arrival must be within its validity window")
        return self
