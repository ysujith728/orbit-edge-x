from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from experiments import core02_real_video as evidence
from shared.detection import Detection, DetectionEvent
from src.edge_ai.video_source import Frame


def event(box: tuple[float, float, float, float]) -> DetectionEvent:
    return DetectionEvent(
        event_id=uuid4(),
        node_id="node-a",
        camera_id="cam-1",
        frame_seq=1,
        captured_at_ms=1,
        detections=(Detection(label="person", bbox_xyxy=box, confidence=0.9),),
    )


def test_evidence_requires_boxes_inside_the_matching_frame() -> None:
    pixels = SimpleNamespace(shape=(20, 30, 3))
    evidence.check_event(event((1, 2, 29, 19)), Frame(pixels, "cam-1", 1, 1))
    with pytest.raises(ValueError, match="outside"):
        evidence.check_event(event((1, 2, 40, 19)), Frame(pixels, "cam-1", 1, 1))
    with pytest.raises(ValueError, match="captured frame"):
        evidence.check_event(event((1, 2, 29, 19)), Frame(pixels, "cam-1", 2, 1))


def test_latency_summary_uses_nearest_rank_p95() -> None:
    assert evidence.summary([float(value) for value in range(1, 101)]) == {
        "mean": 50.5,
        "median": 50.5,
        "p95": 95.0,
        "max": 100.0,
    }


def test_footage_cannot_be_written_inside_the_repository(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = Path(evidence.REPOSITORY) / "evidence-output"
    monkeypatch.setattr(
        sys,
        "argv",
        ["core02", "--clip", "c.mp4", "--model", "m.pt", "--output", str(target)],
    )
    with pytest.raises(SystemExit):
        evidence.main()
    assert "outside the repository" in capsys.readouterr().err
    assert not target.exists()
