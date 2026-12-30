"""Periodic measurements and fixed-workload capability profiling."""

from collections.abc import Callable, Iterator
from datetime import datetime, timedelta
from math import ceil, isfinite
from statistics import median
from time import monotonic, perf_counter, sleep
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from shared.telemetry import ByteCount, Percent, ResourceTelemetry, RuntimeTelemetry
from src.resource_management.resource_monitor import sample_resources

Millis = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class WorkloadMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)
    queue_depth: ByteCount | None = None
    inference_ms: Millis | None = None
    rtt_ms: Millis | None = None
    gpu_percent: Percent | None = None
    battery_percent: Percent | None = None


def periodic_samples(
    node_id: str,
    *,
    host: Callable[[str], ResourceTelemetry] = sample_resources,
    workload: Callable[[], WorkloadMetrics] = WorkloadMetrics,
    period_s: float = 2.0,
    clock: Callable[[], float] = monotonic,
    wait: Callable[[float], None] = sleep,
) -> Iterator[RuntimeTelemetry]:
    """Yield consecutive samples on a monotonic schedule, skipping missed ticks."""
    if not isfinite(period_s) or period_s <= 0:
        raise ValueError("period must be finite and positive")
    scheduled = clock()
    sequence = 0
    while True:
        sample = host(node_id)
        if sample.node_id != node_id:
            raise ValueError("sample belongs to a different node")
        yield RuntimeTelemetry(
            **sample.model_dump(),
            **workload().model_dump(),
            sample_seq=sequence,
        )
        sequence += 1
        scheduled += period_s
        now = clock()
        if scheduled < now:
            scheduled += ceil((now - scheduled) / period_s) * period_s
        wait(max(0.0, scheduled - now))


def is_fresh(sample: RuntimeTelemetry, now: datetime, *, max_age_s: float = 6) -> bool:
    """Compare on the receiver's UTC time. Future readings are unusable."""
    if now.utcoffset() is None or not isfinite(max_age_s) or max_age_s < 0:
        raise ValueError("an aware clock and finite nonnegative age limit are required")
    return timedelta(0) <= now - sample.timestamp <= timedelta(seconds=max_age_s)


class ProfileBenchmark(BaseModel):
    model: str
    provider: str
    warmup_runs: int
    measured_runs: int
    latency_p50_ms: float
    latency_p95_ms: float
    items_per_second: float


def profile_workload(
    model: str,
    provider: str,
    run_one: Callable[[], object],
    *,
    warmup_runs: int = 3,
    measured_runs: int = 20,
    clock: Callable[[], float] = perf_counter,
) -> ProfileBenchmark:
    """Time one completed workload per call, excluding warmup from all statistics."""
    if (
        not model.strip()
        or not provider.strip()
        or warmup_runs < 0
        or measured_runs <= 0
    ):
        raise ValueError("model, provider and valid run counts are required")
    for _ in range(warmup_runs):
        run_one()
    durations = []
    for _ in range(measured_runs):
        start = clock()
        run_one()
        elapsed = clock() - start
        if not isfinite(elapsed) or elapsed <= 0:
            raise ValueError("benchmark clock must advance during the workload")
        durations.append(elapsed)
    ordered = sorted(durations)
    return ProfileBenchmark(
        model=model,
        provider=provider,
        warmup_runs=warmup_runs,
        measured_runs=measured_runs,
        latency_p50_ms=1000 * median(ordered),
        latency_p95_ms=1000 * ordered[ceil(0.95 * measured_runs) - 1],
        items_per_second=measured_runs / sum(ordered),
    )
