"""Version-one search contracts. Answers carry metadata, never images."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from orbit_edge.handover.models import Identifier, Timestamp, Version

MAX_RESULTS = 50


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")


class SearchQuery(Contract):
    labels: tuple[str, ...] = Field(default=(), max_length=16)
    colour: str | None = None
    since_ms: Timestamp
    until_ms: Timestamp
    limit: Annotated[int, Field(ge=1, le=MAX_RESULTS)] = 20
    schema_version: Version = 1

    @model_validator(mode="after")
    def ordered(self):
        if self.since_ms > self.until_ms:
            raise ValueError("search window must be ordered")
        return self


class Sighting(Contract):
    node_id: Identifier
    camera_id: Identifier
    local_track_id: Identifier
    label: str
    colour: str | None
    first_seen_ms: Timestamp
    last_seen_ms: Timestamp
    synthetic: bool
