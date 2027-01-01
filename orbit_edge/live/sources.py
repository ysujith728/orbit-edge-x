"""Camera inputs for a live worker, including a clearly labelled synthetic walk."""

import time
from collections.abc import Sequence
from dataclasses import dataclass

from src.edge_ai.detector import RawDetection
from src.edge_ai.phone_stream import (
    ClipSource,
    PhoneStreamSource,
    StreamStats,
    WebcamSource,
)
from src.edge_ai.video_source import Frame, VideoSource

WIDTH, HEIGHT = 160, 120
BLOCK_W, BLOCK_H = 20, 60


class PolledSource:
    """Give a generated source the same statistics as a real camera."""

    def __init__(self, source: VideoSource, camera_id: str) -> None:
        self._source = source
        self.camera_id = camera_id
        self._frames = 0
        self._started: float | None = None
        self._last = 0.0
        self._status = "connecting"

    def read(self, timeout_s: float = 1.0) -> Frame | None:
        if self._status == "closed":
            time.sleep(timeout_s)
            return None
        frame = self._source.read()
        if frame is None:
            self._status = "closed"
            return None
        self._frames += 1
        self._last = time.monotonic()
        self._started = self._started or self._last
        self._status = "live"
        return frame

    def stats(self) -> StreamStats:
        elapsed = self._last - self._started if self._started is not None else 0
        fps = (self._frames - 1) / elapsed if elapsed > 0 else None
        return StreamStats(self.camera_id, self._status, self._frames, 0, 0, fps)

    def close(self) -> None:
        self._source.close()


@dataclass(frozen=True)
class Walk:
    """A coloured block crossing the picture from left to right."""

    starts_s: float
    lasts_s: float
    bgr: tuple[int, int, int]


class SyntheticWalkSource:
    """Generated frames for demos and tests. No camera or person is involved."""

    def __init__(self, camera_id: str, walks: Sequence[Walk], *, start: float, fps: float = 10):
        self.camera_id = camera_id
        self._walks = tuple(walks)
        self._start = start
        self._period = 1 / fps
        self._sequence = 0
        self._next = time.monotonic()

    def read(self) -> Frame | None:
        import numpy as np

        self._next = max(self._next + self._period, time.monotonic())
        time.sleep(max(0.0, self._next - time.monotonic()))
        # A dim corridor, darker than the block detector's limit, so a viewer sees a place.
        pixels = np.full((HEIGHT, WIDTH, 3), 30, dtype="uint8")
        pixels[90:] = 18
        pixels[28:90, 62:96] = 12
        elapsed = time.monotonic() - self._start
        for walk in self._walks:
            progress = (elapsed - walk.starts_s) / walk.lasts_s
            if 0 <= progress <= 1:
                x = int(progress * (WIDTH - BLOCK_W))
                pixels[30 : 30 + BLOCK_H, x : x + BLOCK_W] = walk.bgr
        self._sequence += 1
        return Frame(pixels, self.camera_id, self._sequence, time.time_ns() // 1_000_000)

    def close(self) -> None:
        pass


class BlockDetector:
    """Finds the synthetic block. It is not an AI model."""

    def detect(self, frame: Frame) -> list[RawDetection]:
        import numpy as np

        rows, columns = np.nonzero(frame.pixels.max(axis=2) > 40)
        if len(rows) == 0:
            return []
        box = (columns.min(), rows.min(), columns.max() + 1, rows.max() + 1)
        return [RawDetection(
            label="person", bbox_xyxy=tuple(float(value) for value in box), confidence=1.0
        )]


def open_camera(camera_id: str, target: str):
    """Return (source, kind) for a URL, ``webcam:0`` or a video file path."""
    if "://" in target:
        return PhoneStreamSource(target, camera_id), "network"
    if target.startswith("webcam:"):
        index = int(target.removeprefix("webcam:"))
        return WebcamSource(index, camera_id), "device"
    return ClipSource(target, camera_id), "file"
