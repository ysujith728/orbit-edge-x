"""Recent pictures of one laptop, held in memory only.

Pictures are kept when something was detected, for a limited time and up to a limited
size. Nothing is written to disk, so stopping the worker removes everything.
"""

from collections import deque
from collections.abc import Callable
from dataclasses import asdict, dataclass
from importlib.util import find_spec
from threading import Lock
from typing import Any

MAX_BOXES = 40


@dataclass(frozen=True)
class Box:
    """One tracked object. Edges are fractions of the picture, from 0 to 1."""

    track_id: str
    label: str
    colour: str | None
    edges: tuple[float, float, float, float]

    def as_dict(self) -> dict:
        return asdict(self) | {"edges": [round(edge, 4) for edge in self.edges]}


@dataclass(frozen=True)
class Picture:
    at_ms: int
    jpeg: bytes
    boxes: tuple[Box, ...] = ()
    aspect: float = 4 / 3  # Width divided by height.


def can_encode() -> bool:
    return find_spec("cv2") is not None


def encode_jpeg(pixels: Any, max_width: int) -> bytes:
    import cv2

    height, width = pixels.shape[:2]
    if width > max_width:
        size = (max_width, max(1, round(height * max_width / width)))
        pixels = cv2.resize(pixels, size, interpolation=cv2.INTER_AREA)
    ok, data = cv2.imencode(".jpg", pixels, [cv2.IMWRITE_JPEG_QUALITY, 70])
    if not ok:
        raise ValueError("picture could not be encoded")
    return data.tobytes()


class ClipStore:
    def __init__(
        self,
        *,
        keep_ms: int = 600_000,
        max_bytes: int = 150_000_000,
        max_width: int = 640,
        synthetic: bool = False,
        encode: Callable[[Any, int], bytes] = encode_jpeg,
    ) -> None:
        if min(keep_ms, max_bytes, max_width) < 1:
            raise ValueError("clip limits must be positive")
        self.keep_ms = keep_ms
        self.synthetic = synthetic
        self._max_bytes = max_bytes
        self._max_width = max_width
        self._encode = encode
        self._lock = Lock()
        self._kept: dict[str, deque[Picture]] = {}
        self._newest: dict[str, Picture] = {}
        self._size = 0
        self._sent = 0

    @property
    def size_bytes(self) -> int:
        with self._lock:
            return self._size

    @property
    def sent_bytes(self) -> int:
        """Picture bytes that have left this laptop since it started."""
        with self._lock:
            return self._sent

    def note_sent(self, size: int) -> None:
        with self._lock:
            self._sent += size

    def add(self, camera_id: str, at_ms: int, pixels: Any, boxes: tuple[Box, ...] = ()) -> None:
        """Remember the newest picture, and keep it for clips when it shows something."""
        height, width = pixels.shape[:2]
        picture = Picture(
            at_ms, self._encode(pixels, self._max_width), boxes[:MAX_BOXES], width / height
        )
        with self._lock:
            self._newest[camera_id] = picture
            if boxes:
                self._kept.setdefault(camera_id, deque()).append(picture)
                self._size += len(picture.jpeg)
            self._prune(at_ms)

    def _prune(self, now_ms: int) -> None:
        for pictures in self._kept.values():
            while pictures and pictures[0].at_ms < now_ms - self.keep_ms:
                self._size -= len(pictures.popleft().jpeg)
        while self._size > self._max_bytes:
            oldest = min((p for p in self._kept.values() if p), key=lambda p: p[0].at_ms)
            self._size -= len(oldest.popleft().jpeg)

    def between(self, camera_id: str, since_ms: int, until_ms: int, now_ms: int) -> list[Picture]:
        with self._lock:
            self._prune(now_ms)
            return [
                picture for picture in self._kept.get(camera_id, ())
                if since_ms <= picture.at_ms <= until_ms
            ]

    def newest(self, camera_id: str, now_ms: int, max_age_ms: int = 5_000) -> Picture | None:
        """A stopped camera has no live picture, rather than an old one."""
        with self._lock:
            picture = self._newest.get(camera_id)
            return picture if picture and now_ms - picture.at_ms <= max_age_ms else None

    def clear(self) -> None:
        with self._lock:
            self._kept.clear()
            self._newest.clear()
            self._size = 0
