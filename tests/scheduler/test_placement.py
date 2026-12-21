from uuid import UUID

import pytest
from pydantic import ValidationError

from orbit_edge.scheduler.fixtures import example
from orbit_edge.scheduler.models import Mode, PlacementDecision, PlacementRequest
from orbit_edge.scheduler.placement import MemoryReservations, place


def test_fixture_compares_forecast_to_baselines_with_preserved_ids():
    request = example()
    for mode, expected in [
        (Mode.STATIC, "worker-a"),
        (Mode.REACTIVE, "worker-a"),
        (Mode.PREDICTIVE, "worker-b"),
    ]:
        result = place(request.model_copy(update={"mode": mode}), MemoryReservations())
        assert result.chosen_node == expected
        assert result.task_id == request.task.task_id
        assert result.assignment_epoch == request.assignment_epoch
        assert PlacementDecision.model_validate_json(result.model_dump_json()) == result


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"providers": {"gpu"}}, "incompatible_model_or_provider"),
        ({"queue_limit": 1}, "queue_full"),
        ({"draining": True}, "inactive_or_stale_heartbeat"),
        ({"inference_ms": 1_200}, "deadline_infeasible"),
    ],
)
def test_hard_filter_and_no_eligible_worker(change, reason):
    request = example()
    a, b = request.workers
    reading = a.history[-1].model_copy(update={"queue_depth": 1})
    a = a.model_copy(update={"history": (*a.history[:-1], reading), **change})
    b = b.model_copy(
        update={"history": (b.history[0].model_copy(update={"timestamp_ms": 3_000}),)}
    )
    result = place(request.model_copy(update={"workers": (a, b)}), MemoryReservations())
    assert result.chosen_node is None
    assert {candidate.reason for candidate in result.alternatives} == {
        reason,
        "stale_telemetry",
    }


def test_tie_and_hint_expiry():
    request = example()
    a, b = request.workers
    b = a.model_copy(update={"node_id": b.node_id, "cameras": frozenset({"camera-b"})})
    payload = request.model_dump()
    payload["workers"] = (b.model_dump(), a.model_dump())
    payload["hint"] = {
        "hint_id": UUID(int=6),
        "source_track": {
            "node_id": "head",
            "camera_id": "camera-a",
            "local_track_id": "person-1",
        },
        "target_camera_id": "camera-b",
        "confidence": 0.9,
        "estimated_arrival_ms": 10_100,
        "expires_at_ms": 10_200,
    }
    current = PlacementRequest.model_validate(payload)
    assert place(current, MemoryReservations()).chosen_node == "worker-b"
    expired = current.model_copy(update={"now_ms": 10_200})
    assert place(expired, MemoryReservations()).chosen_node == "worker-a"


def test_atomic_reservation_does_not_overbook_or_repeat_task():
    request = example()
    worker = request.workers[0].model_copy(update={"queue_limit": 1})
    single = request.model_copy(update={"workers": (worker,)})
    store = MemoryReservations()
    assert place(single, store).chosen_node == worker.node_id
    assert place(single, store).reason == "no_capacity_reserved"
    another = single.model_copy(
        update={"task": single.task.model_copy(update={"task_id": UUID(int=2)})}
    )
    assert place(another, store).reason == "no_capacity_reserved"
    store.release(single.task.task_id)
    assert place(another, store).chosen_node == worker.node_id


def test_remote_cooldown_and_minimum_benefit():
    request = example()
    task = request.task.model_copy(update={"source_node": "worker-a"})
    local = request.model_copy(update={"task": task})
    assert (
        place(local, MemoryReservations()).alternatives[1].reason
        == "insufficient_benefit"
    )
    a, b = local.workers
    slow_local = local.model_copy(
        update={"workers": (a.model_copy(update={"inference_ms": 500}), b)}
    )
    assert place(slow_local, MemoryReservations()).chosen_node == "worker-b"
    recent = slow_local.model_copy(
        update={"task": task.model_copy(update={"previous_assignment_ms": 9_000})}
    )
    assert place(recent, MemoryReservations()).alternatives[1].reason == "cooldown"


def test_rejects_unsupported_version():
    with pytest.raises(ValidationError):
        PlacementRequest.model_validate(example().model_dump() | {"schema_version": 2})
