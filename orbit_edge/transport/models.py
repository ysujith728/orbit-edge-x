"""Version-one transport and peer execution contracts for CORE-04.

Additive unknown fields are tolerated per architecture/contracts.md;
unsupported major schema versions are rejected explicitly.
"""

from __future__ import annotations

import base64
import binascii
from enum import StrEnum
import hashlib
import json
import math
import time
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

SCHEMA_VERSION = 1
DEFAULT_MAX_BODY_BYTES = 65_536
DEFAULT_MAX_TASK_PAYLOAD_BYTES = 32_768
DEFAULT_MAX_EVENTS = 10_000
DEFAULT_MAX_TASK_RESULTS = 1_000

Identifier = Annotated[
    str, StringConstraints(min_length=1, max_length=128, pattern=r"^[^/+#\s\x00]+$")
]
Text = Annotated[str, StringConstraints(min_length=1, max_length=512)]
NonNegativeInt = Annotated[int, Field(strict=True, ge=0)]
PositiveInt = Annotated[int, Field(strict=True, ge=1)]


class TransportError(Exception):
    """Base error for transport and peer execution operations."""


class ContractError(TransportError):
    """Payload violates the transport contract."""


class UnsupportedVersionError(ContractError):
    """Message schema version is missing or unsupported."""


class PayloadTooLargeError(TransportError):
    """Encoded request body or task payload exceeds configured bounds."""


class AuthenticationError(TransportError):
    """Bearer token is missing or invalid."""


class UnsupportedCapabilityError(TransportError):
    """Peer does not advertise the requested task capability."""


class ConflictError(TransportError):
    """Idempotency conflict or stale assignment epoch."""


class CorrelationMismatchError(TransportError):
    """Response correlation fields do not match the originating request."""


class DeadlineExceededError(TransportError):
    """Task deadline passed before execution or completion."""


class TransportTimeoutError(TransportError):
    """Transport call timed out before receiving a response."""


class TransportUnavailableError(TransportError):
    """Optional transport adapter or peer endpoint is unavailable."""


class Contract(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class TaskStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    EXPIRED = "expired"
    REJECTED = "rejected"


def now_ms() -> int:
    return time.time_ns() // 1_000_000


def canonical_json_bytes(data: dict[str, Any]) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def payload_sha256(data: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json_bytes(data)).hexdigest()


def _check_schema_version(raw: dict[str, Any]) -> int:
    if "schema_version" in raw:
        version = raw["schema_version"]
    elif "version" in raw:
        version = raw["version"]
    else:
        raise UnsupportedVersionError("missing schema_version")
    if type(version) is not int or version != SCHEMA_VERSION:
        raise UnsupportedVersionError(f"unsupported schema_version: {version!r}")
    return version


def _reject_non_finite(value: Any, path: str = "payload") -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ContractError(f"{path} contains non-finite float")
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ContractError(f"{path} keys must be strings")
            _reject_non_finite(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_non_finite(item, f"{path}[{index}]")


def normalize_event(event: Any) -> tuple[str, dict[str, Any]]:
    """Normalize starter DetectionEvent, Pydantic v1 models, or dicts.

    Accepts both ``orbit_edge.contracts.DetectionEvent`` and generic v1 event
    dictionaries (such as ``shared.detection.DetectionEvent`` dumps) while
    preserving unknown additive fields.
    """
    if isinstance(event, BaseModel):
        raw: Any = event.model_dump(mode="json")
    elif hasattr(event, "to_dict") and callable(event.to_dict):
        raw = event.to_dict()
    elif isinstance(event, dict):
        raw = dict(event)
    else:
        raise ContractError("event must be a mapping or supported event model")

    if not isinstance(raw, dict):
        raise ContractError("event must serialize to a JSON object")

    _check_schema_version(raw)
    _reject_non_finite(raw, "event")

    event_id_raw = raw.get("event_id")
    if not isinstance(event_id_raw, str):
        raise ContractError("event_id must be a UUID string")
    try:
        event_id = str(UUID(event_id_raw))
    except ValueError as exc:
        raise ContractError("event_id must be a valid UUID") from exc

    node_id = raw.get("node_id")
    if node_id is not None and (not isinstance(node_id, str) or not 1 <= len(node_id) <= 128):
        raise ContractError("node_id must be a non-empty string up to 128 chars")

    normalized = dict(raw)
    normalized["event_id"] = event_id
    return event_id, normalized


class EventAck(Contract):
    event_id: UUID
    accepted: bool
    duplicate: bool
    error: str | None = Field(default=None, max_length=256)
    schema_version: PositiveInt = SCHEMA_VERSION

    @model_validator(mode="after")
    def validate_version(self) -> "EventAck":
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"unsupported schema_version: {self.schema_version}")
        return self


class PeerTask(Contract):
    task_id: UUID
    attempt: PositiveInt
    source_node: Identifier
    capability: Identifier
    payload_ref: Text | None = None
    payload_b64: str | None = None
    deadline_ms: NonNegativeInt
    assignment_epoch: NonNegativeInt
    schema_version: PositiveInt = SCHEMA_VERSION

    @model_validator(mode="after")
    def validate_payload(self) -> "PeerTask":
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"unsupported schema_version: {self.schema_version}")
        if self.payload_ref is None and self.payload_b64 is None:
            raise ValueError("either payload_ref or payload_b64 is required")
        if self.payload_b64 is not None:
            decoded = decode_payload_b64(self.payload_b64)
            if len(decoded) > DEFAULT_MAX_TASK_PAYLOAD_BYTES:
                raise PayloadTooLargeError(
                    f"task payload exceeds {DEFAULT_MAX_TASK_PAYLOAD_BYTES} bytes"
                )
        return self

    def decoded_payload_bytes(self) -> bytes | None:
        if self.payload_b64 is None:
            return None
        return decode_payload_b64(self.payload_b64)

    def fingerprint(self) -> str:
        return payload_sha256(self.model_dump(mode="json"))


def decode_payload_b64(value: str) -> bytes:
    if not isinstance(value, str) or not value:
        raise ContractError("payload_b64 must be a non-empty base64 string")
    try:
        return base64.b64decode(value.encode("ascii"), validate=True)
    except (UnicodeEncodeError, binascii.Error, ValueError) as exc:
        raise ContractError("payload_b64 is not valid base64") from exc


def encode_payload_bytes(raw: bytes, max_bytes: int = DEFAULT_MAX_TASK_PAYLOAD_BYTES) -> str:
    if not isinstance(raw, (bytes, bytearray)):
        raise ContractError("payload bytes must be bytes or bytearray")
    if len(raw) > max_bytes:
        raise PayloadTooLargeError(f"task payload exceeds {max_bytes} bytes")
    return base64.b64encode(bytes(raw)).decode("ascii")


class TaskResult(Contract):
    task_id: UUID
    attempt: PositiveInt
    assignment_epoch: NonNegativeInt
    status: TaskStatus
    result: dict[str, Any] | None = None
    execution_ms: Annotated[float, Field(ge=0.0, allow_inf_nan=False)] | None = None
    error: str | None = Field(default=None, max_length=256)
    schema_version: PositiveInt = SCHEMA_VERSION

    @model_validator(mode="after")
    def validate_version_and_result(self) -> "TaskResult":
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"unsupported schema_version: {self.schema_version}")
        if self.result is not None:
            _reject_non_finite(self.result, "result")
        return self


class LinkTiming(Contract):
    operation: str
    attempts: PositiveInt
    request_bytes: NonNegativeInt
    response_bytes: NonNegativeInt
    duration_ms: Annotated[float, Field(ge=0.0, allow_inf_nan=False)]
    rtt_ms: Annotated[float, Field(ge=0.0, allow_inf_nan=False)] | None = None


class EventDelivery(Contract):
    ack: EventAck
    timing: LinkTiming


class TaskDelivery(Contract):
    result: TaskResult
    timing: LinkTiming


def _parse_contract(model_cls: type[Contract], raw: Any) -> Any:
    if not isinstance(raw, dict):
        raise ContractError(f"{model_cls.__name__} must be a JSON object")
    _check_schema_version(raw)
    try:
        return model_cls.model_validate(raw)
    except PayloadTooLargeError:
        raise
    except ValidationError as exc:
        raise ContractError(f"invalid {model_cls.__name__}: {exc.errors()[0]['msg']}") from exc


def parse_event_ack(raw: Any) -> EventAck:
    return _parse_contract(EventAck, raw)


def parse_peer_task(raw: Any) -> PeerTask:
    return _parse_contract(PeerTask, raw)


def parse_task_result(raw: Any) -> TaskResult:
    return _parse_contract(TaskResult, raw)


def verify_event_ack_correlation(expected_event_id: str, ack: EventAck) -> None:
    if str(ack.event_id) != str(UUID(expected_event_id)):
        raise CorrelationMismatchError(
            f"ack event_id {ack.event_id} does not match request {expected_event_id}"
        )


def verify_task_result_correlation(task: PeerTask, result: TaskResult) -> None:
    if (
        result.task_id != task.task_id
        or result.attempt != task.attempt
        or result.assignment_epoch != task.assignment_epoch
    ):
        raise CorrelationMismatchError(
            "task result correlation mismatch "
            f"(expected task={task.task_id} attempt={task.attempt} epoch={task.assignment_epoch}, "
            f"got task={result.task_id} attempt={result.attempt} epoch={result.assignment_epoch})"
        )
