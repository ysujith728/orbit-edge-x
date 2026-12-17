from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from shared.task import TaskAssignment, TaskState, TaskStatus
from shared.telemetry import ResourceTelemetry


@pytest.fixture
def envelope():
    return {
        "node_id": "worker-1",
        "timestamp": "2026-12-17T15:30:00+05:30",
        "event_id": uuid4(),
    }


@pytest.mark.parametrize(
    "invalid",
    [
        {"timestamp": "2026-12-17T10:00:00"},
        {"schema_version": 2},
        {"node_id": "worker/1"},
        {"node_id": "+"},
        {"node_id": " "},
        {"cpu_percent": -1},
        {"memory_percent": 101},
        {"resource_score": 1.01},
        {"available_memory_mb": float("inf")},
        {"cpu_cores": 0},
        {"disk_free_bytes": -1},
    ],
)
def test_bad_telemetry_is_rejected(envelope, invalid):
    with pytest.raises(ValidationError):
        ResourceTelemetry.model_validate(envelope | {"resource_score": 0.5} | invalid)


def test_task_assignment_and_status_round_trip(envelope):
    assignment = TaskAssignment(
        **envelope, task_id="task-1", attempt_id=1, clip_id="clip-a", task_type="video"
    )
    assert assignment.schema_version == 1
    assert assignment.timestamp == datetime(2026, 12, 17, 10, tzinfo=UTC)
    assert (
        TaskAssignment.model_validate_json(assignment.model_dump_json()) == assignment
    )

    status = TaskStatus(
        **(envelope | {"event_id": uuid4()}),
        task_id=assignment.task_id,
        attempt_id=assignment.attempt_id,
        state="failed",
        error="clip unavailable",
    )
    assert status.state is TaskState.FAILED
    assert TaskStatus.model_validate_json(status.model_dump_json()) == status


def test_invalid_task_and_status(envelope):
    with pytest.raises(ValidationError) as errors:
        TaskAssignment(
            **envelope, task_id="task-1", attempt_id=0, clip_id=" ", task_type="video"
        )
    assert {error["loc"] for error in errors.value.errors()} == {
        ("attempt_id",),
        ("clip_id",),
    }
    with pytest.raises(ValidationError, match="state"):
        TaskStatus(**envelope, task_id="task-1", attempt_id=1, state="unknown")
