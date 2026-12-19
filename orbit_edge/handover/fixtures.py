"""Deterministic annotated routes for independent handover evaluation."""

from uuid import NAMESPACE_URL, uuid5

from .models import CameraEdge, Rect, Topology, TrackEvent
from .predictor import HandoverPredictor

RIGHT_ZONE = Rect(x1=0.75, y1=0, x2=1, y2=1)
BOTTOM_ZONE = Rect(x1=0, y1=0.75, x2=1, y2=1)
TOP_ZONE = Rect(x1=0, y1=0, x2=1, y2=0.25)


def edge(source: str, target: str, zone: Rect, direction: str, count: int = 0) -> CameraEdge:
    return CameraEdge(
        source_camera_id=source, target_camera_id=target, exit_zone=zone,
        direction=direction, transit_min_ms=1_000, transit_max_ms=4_000,
        transition_count=count,
    )


def example_topology() -> Topology:
    return Topology(edges=(
        edge("A", "B", RIGHT_ZONE, "right", 7),
        edge("A", "C", BOTTOM_ZONE, "down", 3),
        edge("B", "D", RIGHT_ZONE, "right", 4),
        edge("B", "E", TOP_ZONE, "up", 5),
    ))


def track_event(camera: str, track: str, timestamp_ms: int, center: tuple[float, float]) -> TrackEvent:
    x, y = center
    return TrackEvent(
        event_id=uuid5(NAMESPACE_URL, f"fixture:{camera}:{track}:{timestamp_ms}"),
        node_id=f"fixture-node-{camera}", camera_id=camera, timestamp_ms=timestamp_ms,
        local_track_id=track, label="toy", bbox=(x - 0.025, y - 0.025, x + 0.025, y + 0.025),
        synthetic=True,
    )


def evaluate_fixture() -> dict:
    routes = [
        ("A", "B", (0.65, 0.45), (0.85, 0.45)),
        ("A", "C", (0.45, 0.65), (0.45, 0.85)),
        ("B", "D", (0.65, 0.55), (0.85, 0.55)),
        ("B", "E", (0.45, 0.35), (0.45, 0.15)),
        ("Z", "Y", (0.65, 0.50), (0.85, 0.50)),
    ]
    now = [0]
    predictor = HandoverPredictor(example_topology(), clock_ms=lambda: now[0])
    observations = []
    for index, (source, expected, before, after) in enumerate(routes):
        track = f"journey-{index}"
        now[0] = index * 10_000
        predictor.consume(track_event(source, track, now[0], before))
        now[0] += 1_000
        result = predictor.consume(track_event(source, track, now[0], after))
        observations.append({
            "source": source, "expected": expected, "status": result.status,
            "predicted": result.hint.target_camera_id if result.hint else None,
            "hint": result.hint.model_dump(mode="json") if result.hint else None,
        })
    total = len(observations)
    correct = sum(row["predicted"] == row["expected"] for row in observations)
    predicted = sum(row["predicted"] is not None for row in observations)
    return {
        "mode": "synthetic labeled route fixture",
        "journeys": total, "predictions": predicted, "correct": correct,
        "abstained": total - predicted, "top1_accuracy": correct / total,
        "coverage": predicted / total, "observations": observations,
    }
