import threading
import time
from types import SimpleNamespace

import pytest

from src.edge_ai.phone_stream import PhoneStreamSource, safe_url

PIXELS = SimpleNamespace(ndim=3, shape=(12, 16, 3))


class Capture:
    """Yields a fixed number of frames, then behaves like a dropped connection."""

    def __init__(self, frames, delay=0.0, opened=True):
        self.frames, self.delay, self.opened, self.released = frames, delay, opened, False

    def isOpened(self):
        return self.opened

    def read(self):
        time.sleep(self.delay)
        if not self.frames:
            return False, None
        self.frames -= 1
        return True, PIXELS

    def release(self):
        self.released = True


def wait_until(check, timeout=3):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if check():
            return True
        time.sleep(0.005)
    return False


def test_slow_reader_gets_newest_frame_and_skips_are_counted():
    source = PhoneStreamSource(
        "http://phone/video", "p1", open_capture=lambda _: Capture(20), retry_s=5
    )
    try:
        assert wait_until(lambda: source.stats().frames_received == 20)
        assert source.read().sequence == 20
        assert source.stats().frames_skipped == 19
        assert source.read(timeout_s=0.01) is None
    finally:
        source.close()


def test_reconnects_after_loss_and_sequence_keeps_increasing():
    captures = [Capture(1), Capture(0, opened=False), Capture(3)]
    opened = []

    def reopen(_):
        capture = captures[min(len(opened), 2)]
        opened.append(capture)
        return capture

    source = PhoneStreamSource(
        "http://phone/video", "p1", open_capture=reopen, retry_s=0.01, max_retry_s=0.02
    )
    try:
        assert wait_until(lambda: source.stats().frames_received == 4)
        assert source.stats().reconnects >= 2
        assert opened[0].released and opened[1].released
        assert source.read().sequence == 4
    finally:
        source.close()


def test_status_never_reports_live_while_disconnected():
    gate = threading.Event()

    def refuse(_):
        gate.set()
        raise OSError("no route")

    source = PhoneStreamSource("http://phone/video", "p1", open_capture=refuse, retry_s=5)
    try:
        assert gate.wait(2)
        assert wait_until(lambda: source.stats().status == "reconnecting")
        assert source.stats().fps is None
    finally:
        source.close()
    assert source.stats().status == "closed"


def test_credentials_are_removed_from_display_url():
    assert safe_url("rtsp://user:pw@10.0.0.5:8554/live?key=1") == "rtsp://10.0.0.5:8554/live"


@pytest.mark.parametrize("url", ["file:///etc/passwd", "clip.mp4", "http://"])
def test_rejects_non_network_sources(url):
    with pytest.raises(ValueError):
        PhoneStreamSource(url, "p1", open_capture=lambda _: Capture(0))
