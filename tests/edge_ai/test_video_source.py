from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest

from src.edge_ai.video_source import (
    OpenCVVideoSource,
    VideoSourceUnavailable,
    open_video,
    open_webcam,
)


def test_source_reads_frames_and_returns_none_at_end(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    capture = Mock()
    capture.isOpened.return_value = True
    pixels = Mock(ndim=3, shape=(12, 16, 3))
    capture.read.side_effect = [(True, pixels), (False, None)]
    monkeypatch.setattr(
        "src.edge_ai.video_source._open_capture", Mock(return_value=capture)
    )
    source = OpenCVVideoSource("clip.mp4", "cam-file")

    first = source.read()

    assert first is not None
    assert (first.camera_id, first.sequence, first.width, first.height) == (
        "cam-file",
        1,
        16,
        12,
    )
    assert first.captured_at_ms > 0
    assert source.read() is None
    source.close()
    capture.release.assert_called_once_with()


def test_source_keeps_each_frames_current_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    capture = Mock()
    capture.isOpened.return_value = True
    capture.read.side_effect = [
        (True, Mock(ndim=3, shape=(12, 16, 3))),
        (True, Mock(ndim=3, shape=(24, 32, 3))),
    ]
    monkeypatch.setattr(
        "src.edge_ai.video_source._open_capture", Mock(return_value=capture)
    )
    source = OpenCVVideoSource("clip.mp4")

    first = source.read()
    second = source.read()

    assert first is not None and (first.width, first.height) == (16, 12)
    assert second is not None and (second.width, second.height) == (32, 24)
    assert (first.sequence, second.sequence) == (1, 2)


def test_unavailable_source_is_explicit(monkeypatch: pytest.MonkeyPatch) -> None:
    capture = Mock()
    capture.isOpened.return_value = False
    monkeypatch.setattr(
        "src.edge_ai.video_source._open_capture", Mock(return_value=capture)
    )

    with pytest.raises(VideoSourceUnavailable):
        open_webcam(99)
    capture.release.assert_called_once_with()


def test_missing_video_path_fails_before_open(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    video_capture = Mock()
    monkeypatch.setattr("src.edge_ai.video_source._open_capture", video_capture)
    with pytest.raises(VideoSourceUnavailable):
        open_video(tmp_path / "missing.mp4")
    video_capture.assert_not_called()


def test_webcam_rejects_negative_index() -> None:
    with pytest.raises(ValueError):
        open_webcam(-1)
