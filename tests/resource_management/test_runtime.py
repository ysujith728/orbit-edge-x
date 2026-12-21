from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError

from shared.telemetry import ResourceTelemetry, RuntimeTelemetry
from src.resource_management.runtime import (
    WorkloadMetrics,
    is_fresh,
    periodic_samples,
    profile_workload,
)


def test_periodic_samples_keep_nulls_and_order_despite_wall_rollback():
    wall = datetime(2026, 12, 19, tzinfo=UTC)
    timestamps = iter([wall, wall - timedelta(seconds=1), wall + timedelta(seconds=5)])
    current = 0.0
    waits = []

    def read(node_id):
        nonlocal current
        current += 0.25
        return ResourceTelemetry(
            node_id=node_id,
            timestamp=next(timestamps),
            event_id=uuid4(),
            resource_score=0,
        )

    def wait(duration):
        nonlocal current
        waits.append(duration)
        current += duration

    readings = periodic_samples(
        "worker",
        host=read,
        workload=lambda: WorkloadMetrics(queue_depth=0, inference_ms=12),
        clock=lambda: current,
        wait=wait,
    )
    first, second, third = (next(readings) for _ in range(3))
    assert [first.sample_seq, second.sample_seq, third.sample_seq] == [0, 1, 2]
    assert waits == [1.75, 1.75]
    assert first.gpu_percent is None and first.queue_depth == 0
    assert first.available_memory_mb is None
    assert second.timestamp < first.timestamp
    assert is_fresh(second, wall)
    assert not is_fresh(third, wall)
    assert not is_fresh(first, wall + timedelta(seconds=7))
    assert RuntimeTelemetry.model_validate_json(first.model_dump_json()) == first


def test_metric_validation_and_bad_period():
    with pytest.raises(ValidationError):
        WorkloadMetrics(queue_depth=-1, rtt_ms=float("inf"), gpu_percent=101)
    with pytest.raises(ValueError, match="period"):
        next(periodic_samples("worker", period_s=0))


def test_profile_excludes_warmup_and_reports_throughput():
    clock = iter([0.0, 0.01, 1.0, 1.03])
    calls = []
    report = profile_workload(
        "detector",
        "cpu",
        lambda: calls.append("frame"),
        warmup_runs=1,
        measured_runs=2,
        clock=lambda: next(clock),
    )
    assert len(calls) == 3
    assert report.latency_p50_ms == pytest.approx(20)
    assert report.latency_p95_ms == pytest.approx(30)
    assert report.items_per_second == pytest.approx(50)
