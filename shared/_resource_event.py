"""Common envelope for resource-management messages."""

from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, StringConstraints, field_validator

Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
NodeId = Annotated[str, StringConstraints(min_length=1, pattern=r"^[^/+#\s\x00]+$")]


class ResourceEvent(BaseModel):
    schema_version: Literal[1] = 1
    node_id: NodeId
    event_id: UUID
    timestamp: AwareDatetime

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        return value.astimezone(UTC)
