from uuid import UUID

import pytest
from pydantic import ValidationError

from orbit_edge.scheduler.fixtures import example
from orbit_edge.scheduler.models import Mode, PlacementDecision, PlacementRequest, Reading
from orbit_edge.scheduler.placement import MemoryReservations, forecast_cpu, place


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


def test_hint_keeps_capacity_free_until_it_expires():
    request = example()
    a, b = request.workers
    b = a.model_copy(update={"node_id": b.node_id})
    a = a.model_copy(update={"cameras": frozenset({"camera-b"})})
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


def _local(cpu, **changes):
    """worker-a owns the task; worker-b is an idle peer with the same speed."""
    request = example()
    a, b = request.workers
    readings = tuple(
        reading.model_copy(update={"cpu_pct": value})
        for reading, value in zip(a.history, cpu)
    )
    idle = tuple(reading.model_copy(update={"cpu_pct": 5}) for reading in b.history)
    return request.model_copy(
        update={
            "task": request.task.model_copy(update={"source_node": "worker-a"}),
            "workers": (
                a.model_copy(update={"history": readings}),
                b.model_copy(update={"history": idle}),
            ),
            **changes,
        }
    )


def test_forecast_overload_moves_work_before_the_queue_grows():
    result = place(_local((50, 75, 95)), MemoryReservations())
    assert result.chosen_node == "worker-b"
    local, _ = result.alternatives
    assert local.scores.predicted_cpu == 1
    assert local.scores.completion_ms == 200


def _forecast(*cpu):
    now = 2_000 * len(cpu)
    return forecast_cpu(
        [
            Reading(
                timestamp_ms=2_000 * (index + 1), cpu_pct=value,
                available_memory_bytes=1, queue_depth=0,
            )
            for index, value in enumerate(cpu)
        ],
        now,
    )


def test_forecast_follows_a_steady_rise_but_not_a_single_jump():
    assert _forecast(20, 40, 60) > 0.6
    assert _forecast(20, 20, 60) == pytest.approx(0.4)
    assert _forecast(60, 40, 20) < 0.2
    assert _forecast(30, 60, 30) == pytest.approx(0.375)
    assert _forecast(None) is None


def test_moderate_forecast_keeps_work_local():
    result = place(_local((40, 45, 50)), MemoryReservations())
    assert result.chosen_node == "worker-a"
    assert result.alternatives[1].reason == "insufficient_benefit"


def test_baselines_do_not_use_the_forecast_slowdown():
    for mode in (Mode.STATIC, Mode.REACTIVE):
        result = place(_local((50, 75, 95), mode=mode), MemoryReservations())
        assert result.alternatives[0].scores.completion_ms == 100


def test_rejects_unsupported_version():
    with pytest.raises(ValidationError):
        PlacementRequest.model_validate(example().model_dump() | {"schema_version": 2})
