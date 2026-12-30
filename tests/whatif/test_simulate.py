import pytest

from orbit_edge.scheduler.fixtures import example
from orbit_edge.whatif import CameraSource, what_if

REQUEST = example()
A, B = REQUEST.workers


def phone(number, node="worker-a", portable=True):
    return CameraSource(camera_id=f"phone-{number}", node_id=node, portable=portable)


def rehearse(workers=(A, B), cameras=(phone(1),), node="worker-a"):
    return what_if(node, workers, cameras, REQUEST.now_ms, model="fixture")


def test_phone_moves_to_surviving_laptop():
    report = rehearse()
    assert report.verdict == "all_cameras_covered"
    assert report.cameras[0].moves_to == "worker-b"
    assert report.simulated


def test_built_in_camera_is_reported_lost():
    report = rehearse(cameras=(phone(1), phone(2, portable=False)))
    assert report.verdict == "some_cameras_lost"
    assert report.cameras[1].reason == "built_in_camera_lost"


def test_several_cameras_spread_over_survivors():
    c = B.model_copy(update={"node_id": "worker-c"})
    report = rehearse((A, B, c), (phone(1), phone(2)))
    assert {item.moves_to for item in report.cameras} == {"worker-b", "worker-c"}


def test_no_room_explains_why():
    report = rehearse((A, B.model_copy(update={"draining": True})))
    assert report.verdict == "all_cameras_lost"
    assert report.cameras[0].rejected == {"worker-b": "inactive_or_stale_heartbeat"}


def test_capacity_runs_out_after_enough_cameras():
    b = B.model_copy(update={"queue_limit": 1})
    report = rehearse((A, b), (phone(1), phone(2)))
    assert [item.moves_to for item in report.cameras] == ["worker-b", None]
    assert report.cameras[1].rejected == {"worker-b": "queue_full"}


def test_laptop_without_cameras_and_unknown_laptop():
    assert rehearse(node="worker-b").verdict == "no_cameras_affected"
    with pytest.raises(ValueError):
        rehearse(node="nobody")
