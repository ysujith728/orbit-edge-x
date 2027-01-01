"""CORE-13: continuous network-camera capture that always serves the newest frame."""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Condition, Event, Thread
from typing import Any
from urllib.parse import urlsplit

from .video_source import Frame, steady_ms

SCHEMES = {"http", "https", "rtsp"}
OPEN_TIMEOUT_MS = 5_000
FPS_WINDOW_S = 5.0


def safe_url(url: str) -> str:
    """Validate a stream URL and return it without credentials or query values."""
    parsed = urlsplit(url)
    if parsed.scheme not in SCHEMES or not parsed.hostname:
        raise ValueError("stream must be an http, https or rtsp URL")
    host = f"[{parsed.hostname}]" if ":" in parsed.hostname else parsed.hostname
    port = f":{parsed.port}" if parsed.port else ""
    return f"{parsed.scheme}://{host}{port}{parsed.path}"


def _open_stream(url: str) -> Any:
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("install requirements-edge-ai.txt to read streams") from exc
    return cv2.VideoCapture(
        url,
        cv2.CAP_FFMPEG,
        [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
            OPEN_TIMEOUT_MS,
            cv2.CAP_PROP_READ_TIMEOUT_MSEC,
            OPEN_TIMEOUT_MS,
        ],
    )


@dataclass(frozen=True)
class StreamStats:
    """Observed stream health. FPS is None until two recent frames exist."""

    camera_id: str
    status: str
    frames_received: int
    frames_skipped: int
    reconnects: int
    fps: float | None


class NewestFrameSource:
    """Capture on a separate thread and keep only the newest frame.

    Slow inference therefore skips frames instead of falling behind live video.
    A lost connection is retried with capped backoff until ``close`` is called.
    With ``reconnect=False`` the first end of input closes the source.
    """

    def __init__(
        self,
        target: Any,
        camera_id: str,
        *,
        open_capture: Callable[[Any], Any],
        reconnect: bool = True,
        retry_s: float = 0.5,
        max_retry_s: float = 5.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not camera_id.strip():
            raise ValueError("camera_id must not be empty")
        if not 0 < retry_s <= max_retry_s:
            raise ValueError("retry delays must be positive and ordered")
        self.camera_id = camera_id
        self._target = target
        self._reconnect = reconnect
        self._open = open_capture
        self._retry_s = retry_s
        self._max_retry_s = max_retry_s
        self._clock = clock
        self._ready = Condition()
        self._stop = Event()
        self._latest: Frame | None = None
        self._sequence = 0
        self._skipped = 0
        self._reconnects = 0
        self._status = "connecting"
        self._arrivals: deque[float] = deque(maxlen=300)
        self._thread = Thread(target=self._capture, daemon=True, name=f"stream-{camera_id}")
        self._thread.start()

    def _set_status(self, status: str) -> None:
        with self._ready:
            self._status = status
            self._ready.notify_all()

    def _capture(self) -> None:
        delay = self._retry_s
        while not self._stop.is_set():
            capture = None
            try:
                capture = self._open(self._target)
                while not self._stop.is_set() and capture.isOpened():
                    ok, pixels = capture.read()
                    if not ok or pixels is None or getattr(pixels, "ndim", 0) != 3:
                        break
                    self._publish(pixels)
                    delay = self._retry_s
            except Exception:  # noqa: BLE001 - any driver failure becomes a retry
                pass
            finally:
                if capture is not None:
                    capture.release()
            if self._stop.is_set() or not self._reconnect:
                break
            with self._ready:
                self._reconnects += 1
            self._set_status("reconnecting")
            self._stop.wait(delay)
            delay = min(delay * 2, self._max_retry_s)
        self._set_status("closed")

    def _publish(self, pixels: Any) -> None:
        with self._ready:
            self._sequence += 1
            if self._latest is not None:
                self._skipped += 1
            self._latest = Frame(
                pixels, self.camera_id, self._sequence, steady_ms()
            )
            self._arrivals.append(self._clock())
            self._status = "live"
            self._ready.notify_all()

    def read(self, timeout_s: float = 1.0) -> Frame | None:
        """Return the newest unread frame, or None if none arrives in time."""
        with self._ready:
            self._ready.wait_for(
                lambda: self._latest is not None or self._status == "closed", timeout_s
            )
            frame, self._latest = self._latest, None
            ended = frame is None and self._status == "closed"
        if ended:
            self._stop.wait(timeout_s)  # A finished clip must not keep its reader busy.
        return frame

    def stats(self) -> StreamStats:
        with self._ready:
            now = self._clock()
            recent = [at for at in self._arrivals if now - at <= FPS_WINDOW_S]
            elapsed = recent[-1] - recent[0] if len(recent) > 1 else 0
            return StreamStats(
                camera_id=self.camera_id,
                status=self._status,
                frames_received=self._sequence,
                frames_skipped=self._skipped,
                reconnects=self._reconnects,
                fps=(len(recent) - 1) / elapsed if elapsed > 0 else None,
            )

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2)


class PhoneStreamSource(NewestFrameSource):
    """A phone or IP camera on the local network."""

    def __init__(
        self,
        url: str,
        camera_id: str,
        *,
        open_capture: Callable[[str], Any] = _open_stream,
        **options: Any,
    ) -> None:
        self.display_url = safe_url(url)
        super().__init__(url, camera_id, open_capture=open_capture, **options)


def _open_webcam(index: int) -> Any:
    from .video_source import _open_capture

    return _open_capture(index)


class WebcamSource(NewestFrameSource):
    """A built-in or USB camera. Reading continuously avoids stale driver buffers."""

    def __init__(self, index: int, camera_id: str, **options: Any) -> None:
        if index < 0:
            raise ValueError("webcam index must be nonnegative")
        super().__init__(index, camera_id, **{"open_capture": _open_webcam, **options})


class _RealTimeClip:
    """Play a file at its own speed, as a live camera would deliver it."""

    def __init__(self, path: str) -> None:
        from .video_source import _open_capture

        self._capture = _open_capture(path)
        rate = self._capture.get(5)  # cv2.CAP_PROP_FPS
        self._period = 1 / rate if 0 < rate <= 240 else 1 / 25
        self._next = time.monotonic()

    def isOpened(self) -> bool:  # noqa: N802 - OpenCV interface
        return self._capture.isOpened()

    def read(self) -> tuple[bool, Any]:
        self._next = max(self._next + self._period, time.monotonic() - 1)
        time.sleep(max(0.0, self._next - time.monotonic()))
        return self._capture.read()

    def release(self) -> None:
        self._capture.release()


class ClipSource(NewestFrameSource):
    """A recorded, consented clip played once in real time."""

    def __init__(self, path: str | Path, camera_id: str, **options: Any) -> None:
        if not Path(path).is_file():
            raise ValueError(f"video file does not exist: {path}")
        super().__init__(
            str(path), camera_id, reconnect=False,
            **{"open_capture": _RealTimeClip, **options},
        )
