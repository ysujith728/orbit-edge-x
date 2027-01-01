"""Typed contracts, configuration, and validation for CORE-08 offline outbox."""

from dataclasses import dataclass
from enum import StrEnum
import json
import math
from typing import Any, Callable, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from orbit_edge.contracts import SCHEMA_VERSION, DetectionEvent
from orbit_edge.handover.models import TrackEvent

# NFR-06 default bounds: 10,000 entries or 50 MiB total storage.
DEFAULT_MAX_ENTRIES = 10_000
DEFAULT_MAX_BYTES = 50 * 1024 * 1024
DEFAULT_MAX_EVENT_BYTES = 64 * 1024
DEFAULT_MAX_ATTEMPTS = 5
DEFAULT_BASE_DELAY_MS = 500
DEFAULT_MAX_DELAY_MS = 30_000
DEFAULT_JITTER_RATIO = 0.2
DEFAULT_SEND_TIMEOUT_MS = 5_000


class OutboxStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    DEAD_LETTER = "dead_letter"


class OutboxEventKind(StrEnum):
    DETECTION = "detection"
    TRACK = "track"


class EventAck(BaseModel):
    """Acknowledgement contract from Head/receiver to C08 (architecture/contracts.md)."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    event_id: UUID
    accepted: bool = Field(strict=True)
    duplicate: bool = Field(strict=True)
    error: str | None = None


@dataclass(frozen=True)
class OutboxConfig:
    """Bounds and retry policy for DurableOutbox."""

    max_entries: int = DEFAULT_MAX_ENTRIES
    max_bytes: int = DEFAULT_MAX_BYTES
    max_event_bytes: int = DEFAULT_MAX_EVENT_BYTES
    max_attempts: int = DEFAULT_MAX_ATTEMPTS
    base_delay_ms: int = DEFAULT_BASE_DELAY_MS
    max_delay_ms: int = DEFAULT_MAX_DELAY_MS
    jitter_ratio: float = DEFAULT_JITTER_RATIO
    send_timeout_ms: int = DEFAULT_SEND_TIMEOUT_MS

    def __post_init__(self) -> None:
        if type(self.max_entries) is not int or self.max_entries < 1:
            raise ValueError("max_entries must be a positive int")
        if type(self.max_bytes) is not int or self.max_bytes < 1:
            raise ValueError("max_bytes must be a positive int")
        if type(self.max_event_bytes) is not int or self.max_event_bytes < 1:
            raise ValueError("max_event_bytes must be a positive int")
        if self.max_event_bytes > self.max_bytes:
            raise ValueError("max_event_bytes cannot exceed max_bytes")
        if type(self.max_attempts) is not int or self.max_attempts < 1:
            raise ValueError("max_attempts must be a positive int")
        if type(self.base_delay_ms) is not int or self.base_delay_ms < 0:
            raise ValueError("base_delay_ms must be a non-negative int")
        if type(self.max_delay_ms) is not int or self.max_delay_ms < self.base_delay_ms:
            raise ValueError("max_delay_ms must be >= base_delay_ms")
        if (
            isinstance(self.jitter_ratio, bool)
            or not isinstance(self.jitter_ratio, (int, float))
            or not math.isfinite(self.jitter_ratio)
            or not 0.0 <= float(self.jitter_ratio) <= 1.0
        ):
            raise ValueError("jitter_ratio must be a finite number in [0.0, 1.0]")
        if type(self.send_timeout_ms) is not int or self.send_timeout_ms < 0:
            raise ValueError("send_timeout_ms must be a non-negative int")


@dataclass(frozen=True)
class OutboxEntry:
    event_id: str
    event_kind: OutboxEventKind
    payload: dict[str, Any]
    payload_bytes: int
    schema_version: int
    status: OutboxStatus
    attempts: int
    next_attempt_at_ms: int
    created_at_ms: int
    updated_at_ms: int
    sent_at_ms: int | None
    last_error: str | None


@dataclass(frozen=True)
class EnqueueResult:
    status: str  # "enqueued" | "duplicate" | "rejected"
    event_id: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class AckResult:
    status: str  # "acknowledged" | "duplicate_ack" | "nack" | "rejected"
    event_id: str | None = None
    deleted: bool = False
    error: str | None = None


@dataclass(frozen=True)
class FlushSummary:
    attempted: int = 0
    acknowledged: int = 0
    duplicates: int = 0
    retried: int = 0
    timed_out: int = 0
    dead_lettered: int = 0
    invalid_acks: int = 0
    errors: tuple[str, ...] = ()
    refused: int = 0


class RefusedForever(Exception):
    """The receiver will never accept this record, so sending it again is pointless."""


@dataclass(frozen=True)
class OutboxStats:
    pending_count: int
    sent_count: int
    dead_letter_count: int
    total_entries: int
    total_bytes: int
    dropped_count: int
    acked_count: int
    duplicate_suppressed_count: int
    invalid_ack_count: int
    retry_count: int
    timeout_count: int
    refused_count: int = 0


class Sender(Protocol):
    def __call__(self, event: dict[str, Any]) -> dict[str, Any] | EventAck | None: ...


ClockMs = Callable[[], int]
RngFn = Callable[[], float]


def _is_valid_identifier(value: Any) -> bool:
    return isinstance(value, str) and 1 <= len(value) <= 128


def _is_non_negative_int(value: Any) -> bool:
    return type(value) is int and value >= 0


def _is_finite_number(value: Any) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(float(value))
    )


def _validate_v1_detections(detections: Any) -> None:
    if not isinstance(detections, list):
        raise ValueError("detections must be a list")
    for item in detections:
        if not isinstance(item, dict):
            raise ValueError("each detection must be an object")
        label = item.get("label")
        bbox = item.get("bbox_xyxy")
        confidence = item.get("confidence")
        if not _is_valid_identifier(label):
            raise ValueError("invalid detection label")
        if (
            not isinstance(bbox, (list, tuple))
            or len(bbox) != 4
            or not all(_is_finite_number(coord) for coord in bbox)
        ):
            raise ValueError("invalid detection bbox_xyxy")
        if bbox[0] >= bbox[2] or bbox[1] >= bbox[3]:
            raise ValueError("detection bbox_xyxy must have positive width and height")
        if not _is_finite_number(confidence) or not 0.0 <= float(confidence) <= 1.0:
            raise ValueError("invalid detection confidence")


def validate_event_payload(
    event: dict[str, Any] | DetectionEvent | TrackEvent,
) -> tuple[str, OutboxEventKind, int, dict[str, Any], str, int]:
    """Validate a DetectionEvent or TrackEvent payload.

    Returns (event_id, event_kind, schema_version, normalized_payload, payload_json, payload_bytes).
    Tolerates unknown extra fields per architecture/contracts.md while strictly rejecting
    malformed fields or unsupported schema versions.
    """
    if isinstance(event, DetectionEvent):
        payload: Any = event.to_dict()
    elif isinstance(event, TrackEvent):
        payload = event.model_dump(mode="json")
    else:
        payload = event

    if not isinstance(payload, dict):
        raise ValueError("event must be an object")

    schema_version = payload.get("schema_version")
    if type(schema_version) is not int or schema_version != SCHEMA_VERSION:
        raise ValueError("unsupported schema_version")

    raw_event_id = payload.get("event_id")
    if not isinstance(raw_event_id, str):
        raise ValueError("event_id must be a UUID string")
    try:
        parsed_uuid = UUID(raw_event_id)
    except ValueError as exc:
        raise ValueError("invalid event_id UUID") from exc
    event_id = str(parsed_uuid)

    if not _is_valid_identifier(payload.get("node_id")) or not _is_valid_identifier(
        payload.get("camera_id")
    ):
        raise ValueError("invalid node_id or camera_id")

    if type(payload.get("synthetic")) is not bool:
        raise ValueError("synthetic must be a boolean")

    if "local_track_id" in payload:
        try:
            TrackEvent.model_validate(payload)
        except ValidationError as exc:
            raise ValueError(f"invalid TrackEvent: {exc}") from exc
        event_kind = OutboxEventKind.TRACK
    elif "bright_pixels" in payload:
        if not all(
            _is_non_negative_int(payload.get(field))
            for field in ("frame_seq", "captured_at_ms", "bright_pixels")
        ):
            raise ValueError("invalid starter DetectionEvent numeric fields")
        event_kind = OutboxEventKind.DETECTION
    elif "detections" in payload:
        if not all(
            _is_non_negative_int(payload.get(field))
            for field in ("frame_seq", "captured_at_ms")
        ):
            raise ValueError("invalid DetectionEvent numeric fields")
        _validate_v1_detections(payload["detections"])
        event_kind = OutboxEventKind.DETECTION
    else:
        raise ValueError("event must be a valid DetectionEvent or TrackEvent")

    normalized = dict(payload)
    normalized["event_id"] = event_id
    try:
        payload_json = json.dumps(
            normalized,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("event payload must be strict JSON-serializable") from exc

    payload_bytes = len(payload_json.encode("utf-8"))
    return event_id, event_kind, schema_version, normalized, payload_json, payload_bytes


def parse_event_ack(raw_ack: dict[str, Any] | EventAck) -> EventAck:
    """Strictly validate an acknowledgement object."""
    if isinstance(raw_ack, EventAck):
        return raw_ack
    if not isinstance(raw_ack, dict):
        raise ValueError("ack must be an object")
    try:
        return EventAck.model_validate(raw_ack)
    except ValidationError as exc:
        raise ValueError(f"invalid EventAck: {exc}") from exc
