"""Ghost View: describe people as body points, so a viewer sees movement without a picture.

Points are worked out from the newest picture only when somebody asks, on the laptop that
owns the camera. The answer is numbers. It contains no image data.
"""

import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from math import cos, sin
from threading import Lock
from typing import Protocol

from .store import Picture

POINTS = 17  # COCO order: nose, eyes, ears, shoulders, elbows, wrists, hips, knees, ankles.
SAME_PERSON = 0.3
ENOUGH_POINTS = 5
# Half the usual size found the same people in under half the time on two test photos.
POSE_SIZE = 320
# After each pose run, rest this many times as long, so detection keeps most of the processor.
REST = 2

Edges = tuple[float, float, float, float]


@dataclass(frozen=True)
class Figure:
    """Edges and points are fractions of the picture. A point that is not visible is None."""

    edges: Edges
    points: tuple[tuple[float, float] | None, ...]


class PoseEstimator(Protocol):
    def estimate(self, picture: Picture) -> list[Figure]: ...


class YoloPose:
    """Ultralytics pose model on the CPU."""

    def __init__(
        self, model: str = "yolo11n-pose.pt", confidence: float = 0.35, point: float = 0.4
    ) -> None:
        from ultralytics import YOLO

        self._model = YOLO(model)
        self._confidence = confidence
        self._point = point

    def estimate(self, picture: Picture) -> list[Figure]:
        import cv2
        import numpy as np

        pixels = cv2.imdecode(np.frombuffer(picture.jpeg, "uint8"), cv2.IMREAD_COLOR)
        (result,) = self._model.predict(
            pixels, device="cpu", conf=self._confidence, imgsz=POSE_SIZE, verbose=False
        )
        if result.keypoints is None or result.keypoints.conf is None:
            return []
        figures = []
        for edges, points, scores in zip(
            result.boxes.xyxyn.tolist(), result.keypoints.xyn.tolist(),
            result.keypoints.conf.tolist(), strict=True,
        ):
            figures.append(Figure(tuple(edges), tuple(
                (x, y) if score >= self._point else None
                for (x, y), score in zip(points, scores, strict=True)
            )))
        return figures


class WalkingPose:
    """Invented limbs inside each tracked box, for generated pictures. It is not an AI model."""

    def estimate(self, picture: Picture) -> list[Figure]:
        swing = sin(picture.at_ms / 160)
        lift = abs(cos(picture.at_ms / 160)) * 0.03
        shape = (
            (0.5, 0.1), (0.46, 0.08), (0.54, 0.08), (0.42, 0.1), (0.58, 0.1),
            (0.25, 0.26), (0.75, 0.26), (0.2 - swing * 0.12, 0.42), (0.8 + swing * 0.12, 0.42),
            (0.2 - swing * 0.3, 0.55), (0.8 - swing * 0.3, 0.55), (0.34, 0.56), (0.66, 0.56),
            (0.34 + swing * 0.2, 0.76 - lift), (0.66 - swing * 0.2, 0.76 - lift),
            (0.34 + swing * 0.34, 0.97), (0.66 - swing * 0.34, 0.97),
        )
        return [
            Figure(box.edges, tuple(
                (min(1.0, max(0.0, left + x * (right - left))), top + y * (bottom - top))
                for x, y in shape
            ))
            for box in picture.boxes if box.label == "person"
            for left, top, right, bottom in [box.edges]
        ]


def overlap(first: Edges, second: Edges) -> float:
    """Shared area divided by combined area."""
    width = min(first[2], second[2]) - max(first[0], second[0])
    height = min(first[3], second[3]) - max(first[1], second[1])
    if width <= 0 or height <= 0:
        return 0.0
    shared = width * height
    areas = sum((box[2] - box[0]) * (box[3] - box[1]) for box in (first, second))
    return shared / (areas - shared)


def _fraction(value: float) -> float:
    return round(min(1.0, max(0.0, value)), 3)


class GhostMaker:
    """Name each figure after its tracked person, without slowing detection down.

    The pose model takes turns with the detector through ``turn`` instead of running beside
    it, and then rests. During the rest a viewer receives the previous figures again.
    """

    def __init__(
        self,
        pose: PoseEstimator,
        turn: AbstractContextManager | None = None,
        *,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        self._pose = pose
        self._turn = turn or Lock()
        self._clock = clock
        self._lock = Lock()
        self._rest_until = 0.0
        self._last: dict[str, dict] = {}

    def describe(self, camera_id: str, picture: Picture) -> dict:
        with self._lock:
            known = self._last.get(camera_id)
            if known and (known["at_ms"] == picture.at_ms or self._clock() < self._rest_until):
                return known
            with self._turn:
                started = self._clock()
                figures = self._pose.estimate(picture)
                took = self._clock() - started
            self._rest_until = self._clock() + REST * took
            figures = [
                figure for figure in figures
                if sum(point is not None for point in figure.points) >= ENOUGH_POINTS
            ]
            view = self._view(picture, figures) | {"pose_ms": round(took * 1000, 1)}
            self._last[camera_id] = view
            return view

    @staticmethod
    def _view(picture: Picture, figures: list[Figure]) -> dict:
        people = [box for box in picture.boxes if box.label == "person"]
        pairs = sorted(
            ((overlap(figure.edges, box.edges), i, j)
             for i, figure in enumerate(figures) for j, box in enumerate(people)),
            reverse=True,
        )
        match: dict[int, int] = {}
        for score, i, j in pairs:
            if score >= SAME_PERSON and i not in match and j not in match.values():
                match[i] = j
        return {
            "schema_version": 1,
            "at_ms": picture.at_ms,
            "aspect": round(picture.aspect, 4),
            "figures": [
                {
                    "track_id": people[match[i]].track_id if i in match else None,
                    "colour": people[match[i]].colour if i in match else None,
                    "points": [
                        None if point is None else [_fraction(point[0]), _fraction(point[1])]
                        for point in figure.points
                    ],
                }
                for i, figure in enumerate(figures)
            ],
            # Objects, and people whose limbs could not be seen, are shown as outlines.
            "outlines": [
                box.as_dict() for box in picture.boxes
                if box.label != "person" or people.index(box) not in match.values()
            ],
        }
