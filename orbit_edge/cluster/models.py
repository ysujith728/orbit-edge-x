"""Version-one membership contracts. Unknown additive fields are tolerated."""

from enum import StrEnum
from typing import Annotated
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Identifier = Annotated[
    str, StringConstraints(min_length=1, max_length=128, pattern=r"^[^/+#\s\x00]+$")
]
Text = Annotated[str, StringConstraints(min_length=1, max_length=128)]
Version = Annotated[int, Field(strict=True, ge=1, le=1)]
Sequence = Annotated[int, Field(strict=True, ge=0)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class Capabilities(Contract):
    cpu_cores: Annotated[int, Field(strict=True, gt=0)] | None
    memory_bytes: Annotated[int, Field(strict=True, gt=0)] | None
    providers: tuple[Text, ...] = Field(max_length=64)
    models: tuple[Text, ...] = Field(max_length=128)


class NodeRegistration(Contract):
    node_id: Identifier
    endpoint: Annotated[str, StringConstraints(min_length=1, max_length=512)]
    capabilities: Capabilities
    cameras: tuple[Identifier, ...] = Field(max_length=128)
    version: Version = 1

    @field_validator("endpoint")
    @classmethod
    def valid_endpoint(cls, value: str) -> str:
        if any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in value) or any(
            char in value for char in "\\?#"
        ):
            raise ValueError("endpoint must be an HTTP(S) origin")
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("endpoint must be an HTTP(S) origin")
        if parsed.port == 0:
            raise ValueError("endpoint port must be positive")
        hostname = parsed.hostname
        host = f"[{hostname}]" if ":" in hostname else hostname
        default_port = 80 if parsed.scheme == "http" else 443
        port = f":{parsed.port}" if parsed.port not in (None, default_port) else ""
        return f"{parsed.scheme}://{host}{port}"

    @field_validator("cameras")
    @classmethod
    def unique_cameras(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("camera IDs must be unique")
        return value


class SessionRequest(Contract):
    session_id: UUID
    version: Version = 1


class Heartbeat(SessionRequest):
    sequence: Sequence


class NodeStatus(StrEnum):
    ACTIVE = "active"
    SUSPECTED = "suspected"
    OFFLINE = "offline"
    DRAINING = "draining"
    REMOVED = "removed"
