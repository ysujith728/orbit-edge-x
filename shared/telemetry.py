"""Version 1 worker resource telemetry."""

from typing import Annotated

from pydantic import Field

from shared._resource_event import ResourceEvent

Percent = Annotated[float, Field(ge=0, le=100)]
ByteCount = Annotated[int, Field(ge=0)]


class ResourceTelemetry(ResourceEvent):
    cpu_percent: Percent | None = None
    memory_percent: Percent | None = None
    available_memory_mb: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None = (
        None
    )
    cpu_cores: Annotated[int, Field(gt=0)] | None = None
    disk_total_bytes: ByteCount | None = None
    disk_free_bytes: ByteCount | None = None
    resource_score: Annotated[float, Field(ge=0, le=1)]
