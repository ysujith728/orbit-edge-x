"""OpenCV webcam and prerecorded-video frame sources."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

Image = Any

_WALL_MINUS_STEADY = time.time() - time.monotonic()


def steady_ms() -> int:
    """Wall time that never jumps, so a clock correction cannot stop a camera."""
    return int((_WALL_MINUS_STEADY + time.monotonic()) * 1000)


@dataclass(frozen=True)
class Frame:
    """A locally held BGR frame and its capture metadata."""

    pixels: Image
    camera_id: str
    sequence: int
    captured_at_ms: int

    @property
    def width(self) -> int:
        return int(self.pixels.shape[1])

    @property
    def height(self) -> int:
        return int(self.pixels.shape[0])


class VideoSource(Protocol):
    """Interface implemented by real and fixture video sources."""

    def read(self) -> Frame | None: ...

    def close(self) -> None: ...


class VideoSourceUnavailable(RuntimeError):
    """Raised when OpenCV cannot open the requested source."""


class OpenCVVideoSource:
    """Read frames from a webcam index or a prerecorded video path."""

    def __init__(self, source: int | str | Path, camera_id: str | None = None) -> None:
        if isinstance(source, bool) or not isinstance(source, (int, str, Path)):
            raise TypeError("source must be a webcam index or video path")
        self.camera_id = camera_id or (
            f"camera-{source}" if isinstance(source, int) else Path(source).stem
        )
        self._capture = _open_capture(
            source if isinstance(source, int) else str(source)
        )
        self._sequence = 0
        if not self._capture.isOpened():
            self._capture.release()
            raise VideoSourceUnavailable(f"could not open video source: {source}")

    def read(self) -> Frame | None:
        ok, pixels = self._capture.read()
        if not ok:
            return None
        if (
            pixels is None
            or pixels.ndim != 3
            or pixels.shape[0] < 1
            or pixels.shape[1] < 1
        ):
            raise ValueError("video source returned an invalid frame")
        self._sequence += 1
        return Frame(
            pixels, self.camera_id, self._sequence, steady_ms()
        )

    def close(self) -> None:
        self._capture.release()


def open_video(path: str | Path, camera_id: str | None = None) -> OpenCVVideoSource:
    """Open a prerecorded video file."""
    video_path = Path(path)
    if not video_path.is_file():
        raise VideoSourceUnavailable(f"video file does not exist: {video_path}")
    return OpenCVVideoSource(video_path, camera_id)


def open_webcam(index: int = 0, camera_id: str | None = None) -> OpenCVVideoSource:
    """Open a webcam by OpenCV device index."""
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise ValueError("webcam index must be a non-negative integer")
    return OpenCVVideoSource(index, camera_id)


def _open_capture(source: int | str) -> Any:
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("install requirements-edge-ai.txt to capture video") from exc
    return cv2.VideoCapture(source)
