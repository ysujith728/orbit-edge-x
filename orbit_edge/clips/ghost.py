"""Ghost View: describe people as body points, so a viewer sees movement without a picture.

Points are worked out from the newest picture only when somebody asks, on the laptop that
owns the camera. The answer is numbers. It contains no image data.
"""

import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from math import ceil, cos, sin
from threading import Lock
from typing import Protocol

from .store import Picture

POINTS = 17  # COCO order: nose, eyes, ears, shoulders, elbows, wrists, hips, knees, ankles.
SAME_PERSON = 0.3
ENOUGH_POINTS = 5
# Each tracked person is enlarged into one cell of a sheet, and the model reads the sheet once.
CELL = 128
SHEET = (320, 640)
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
        """Distant people are too small to read in the whole picture, so look at each one enlarged."""
        import cv2
        import numpy as np

        people = [box for box in picture.boxes if box.label == "person"]
        if not people:
            return []
        pixels = cv2.imdecode(np.frombuffer(picture.jpeg, "uint8"), cv2.IMREAD_COLOR)
        height, width = pixels.shape[:2]
        across = ceil(len(people) ** 0.5)
        side = min(SHEET[1], max(SHEET[0], across * CELL))
        cell = side // across
        sheet = np.full((side, side, 3), 114, dtype="uint8")
        places = []
        for number, box in enumerate(people):
            x1, y1, x2, y2 = box.edges
            spare_x, spare_y = (x2 - x1) * 0.15, (y2 - y1) * 0.1
            left, top = max(0, int((x1 - spare_x) * width)), max(0, int((y1 - spare_y) * height))
            right = min(width, max(left + 1, ceil((x2 + spare_x) * width)))
            bottom = min(height, max(top + 1, ceil((y2 + spare_y) * height)))
            crop = pixels[top:bottom, left:right]
            scale = (cell - 8) / max(crop.shape[:2])
            size = (max(1, round(crop.shape[1] * scale)), max(1, round(crop.shape[0] * scale)))
            crop = cv2.resize(crop, size)
            row, column = divmod(number, across)
            x, y = column * cell + 4, row * cell + 4
            sheet[y : y + crop.shape[0], x : x + crop.shape[1]] = crop
            places.append((x, y, left, top, scale))
        (result,) = self._model.predict(
            sheet, device="cpu", conf=self._confidence, imgsz=32 * ceil(side / 32), verbose=False
        )
        if result.keypoints is None or result.keypoints.conf is None:
            return []
        best: dict[int, tuple[float, tuple]] = {}
        for (x1, y1, x2, y2), points, scores in zip(
            result.boxes.xyxy.tolist(), result.keypoints.xy.tolist(),
            result.keypoints.conf.tolist(), strict=True,
        ):
            number = int((y1 + y2) / 2 // cell) * across + int((x1 + x2) / 2 // cell)
            total = sum(scores) * (x2 - x1) * (y2 - y1)
            # A neighbour can lean into the same cell. The larger, clearer figure is the person.
            if number >= len(people) or total <= best.get(number, (0, ()))[0]:
                continue
            x, y, left, top, scale = places[number]
            best[number] = (total, tuple(
                (((px - x) / scale + left) / width, ((py - y) / scale + top) / height)
                if score >= self._point else None
                for (px, py), score in zip(points, scores, strict=True)
            ))
        return [Figure(people[number].edges, points) for number, (_, points) in best.items()]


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
