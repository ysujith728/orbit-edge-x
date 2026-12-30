"""Version-one expected-arrival contract."""

from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from orbit_edge.handover.models import Identifier, Timestamp, Version


class ArrivalStatus(StrEnum):
    PENDING = "pending"
    ARRIVED = "arrived"
    MISSING = "missing"
    ARRIVED_LATE = "arrived_late"
    UNVERIFIABLE = "unverifiable"


class Arrival(BaseModel):
    """One prediction that an object leaving a camera will reach another."""

    model_config = ConfigDict(frozen=True)

    arrival_id: UUID
    label: str
    source_camera_id: Identifier
    target_camera_id: Identifier
    status: ArrivalStatus
    left_at_ms: Timestamp
    expected_at_ms: Timestamp
    deadline_ms: Timestamp
    resolved_at_ms: Timestamp | None = None
    may_have_returned: bool = False
    synthetic: bool = False
    schema_version: Version = 1
