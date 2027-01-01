"""Additive version-one messages used only by the live slice."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from orbit_edge.handover.models import Identifier, Version

Count = Annotated[int, Field(ge=0)]


class StreamReport(BaseModel):
    """Health of one camera stream as measured by the laptop reading it."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    camera_id: Identifier
    kind: Literal["network", "device", "file", "synthetic"]
    status: Literal["connecting", "live", "reconnecting", "closed"]
    fps: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None
    frames_received: Count
    frames_skipped: Count
    reconnects: Count
    pace: Literal["steady", "active", "waking", "on_guard", "idle"] | None = None
    target_fps: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None = None
    analysed: Count | None = None

    @property
    def portable(self) -> bool:
        return self.kind in {"network", "synthetic"}


class WakeRequest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    node_id: Identifier
    session_id: UUID
    schema_version: Version = 1


class StreamUpdate(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    node_id: Identifier
    session_id: UUID
    streams: tuple[StreamReport, ...] = Field(max_length=128)
    outbox_pending: Count | None = None
    video_bytes: Count | None = None  # Picture bytes opened by viewers, since this laptop started.
    schema_version: Version = 1
