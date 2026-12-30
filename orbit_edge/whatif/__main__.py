"""Rehearse losing a synthetic laptop: python -m orbit_edge.whatif."""

from orbit_edge.scheduler.fixtures import example

from . import CameraSource, what_if

if __name__ == "__main__":
    request = example()
    print(
        what_if(
            "worker-a",
            request.workers,
            (
                CameraSource(camera_id="phone-1", node_id="worker-a", portable=True),
                CameraSource(camera_id="webcam-a", node_id="worker-a", portable=False),
            ),
            request.now_ms,
            model="fixture",
        ).model_dump_json(indent=2)
    )
