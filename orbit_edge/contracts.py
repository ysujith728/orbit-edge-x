"""Versioned metadata envelope shared by the initial cores."""

from dataclasses import asdict, dataclass
import time
import uuid


SCHEMA_VERSION = 1


@dataclass(frozen=True)
class DetectionEvent:
    event_id: str
    node_id: str
    camera_id: str
    frame_seq: int
    captured_at_ms: int
    bright_pixels: int
    synthetic: bool
    schema_version: int = SCHEMA_VERSION

    @classmethod
    def create(cls, node_id: str, frame_seq: int, bright_pixels: int,
               captured_at_ms: int) -> "DetectionEvent":
        return cls(str(uuid.uuid4()), node_id, f"{node_id}-camera",
                   frame_seq, captured_at_ms, bright_pixels, True)

    @classmethod
    def parse(cls, payload: dict) -> "DetectionEvent":
        if not isinstance(payload, dict):
            raise ValueError("event must be an object")
        try:
            event = cls(**payload)
            uuid.UUID(event.event_id)
        except (TypeError, ValueError, AttributeError) as exc:
            raise ValueError("invalid event fields") from exc
        if any(not isinstance(value, str) or not 1 <= len(value) <= 128
               for value in (event.node_id, event.camera_id)):
            raise ValueError("invalid identifiers")
        if any(type(value) is not int or value < 0 for value in
               (event.frame_seq, event.captured_at_ms, event.bright_pixels)):
            raise ValueError("invalid numeric fields")
        if (type(event.schema_version) is not int
                or event.schema_version != SCHEMA_VERSION
                or type(event.synthetic) is not bool):
            raise ValueError("unsupported version or source")
        return event

    def to_dict(self) -> dict:
        return asdict(self)


def now_ms() -> int:
    return time.time_ns() // 1_000_000

