"""Print a synthetic arrival, a missing arrival and a blind-camera case."""

import json

from orbit_edge.handover.fixtures import example_topology, track_event
from orbit_edge.handover.predictor import HandoverPredictor

from .monitor import ArrivalMonitor


def run_case(arrives: bool, camera_live: bool) -> dict:
    now = [0]
    predictor = HandoverPredictor(example_topology(), clock_ms=lambda: now[0])
    monitor = ArrivalMonitor()
    for stamp, x in ((0, 0.65), (1_000, 0.85)):
        now[0] = stamp
        event = track_event("A", "person-1", stamp, (x, 0.45))
        prediction = predictor.consume(event)
        monitor.observe(event)
        if prediction.hint:
            monitor.expect(prediction.hint, event)
    if arrives:
        (result,) = monitor.observe(track_event("B", "person-9", 3_000, (0.1, 0.45)))
    else:
        (result,) = monitor.tick(20_000, lambda _: camera_live)
    return result.model_dump(mode="json")


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "mode": "synthetic fixture",
                "reached_camera_b": run_case(True, True),
                "never_arrived": run_case(False, True),
                "camera_b_was_down": run_case(False, False),
            },
            indent=2,
        )
    )
