"""Filter, rank and atomically reserve capacity for one bounded placement."""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from math import ceil
from threading import Lock
from typing import Protocol
from uuid import UUID, uuid4

from orbit_edge.scheduler.models import (
    Alternative,
    Mode,
    PlacementDecision,
    PlacementRequest,
    Reading,
    ScoreComponents,
    Task,
    Worker,
)

FRESH_MS = 6_000
FORECAST_MS = 5_000
TREND_WEIGHT = 0.75
COOLDOWN_MS = 10_000
MEMORY_RESERVE = 256 * 1024**2
# Starting values to calibrate on the testbed: above this forecast a worker is
# assumed to slow down, reaching twice its profiled inference time at 100% CPU.
SATURATION_CPU = 0.8
HINT_CONFIDENCE = 0.75


class ReservationStore(Protocol):
    def reserve(self, task: Task, worker: Worker, now_ms: int) -> bool: ...


@dataclass(frozen=True)
class Reservation:
    node_id: str
    memory_bytes: int
    expires_at_ms: int


class MemoryReservations:
    """Single-process implementation. Release on completion or cancellation."""

    def __init__(self):
        self._lock = Lock()
        self._active: dict[UUID, Reservation] = {}

    def reserve(self, task: Task, worker: Worker, now_ms: int) -> bool:
        with self._lock:
            self._active = {
                key: value
                for key, value in self._active.items()
                if value.expires_at_ms > now_ms
            }
            if task.task_id in self._active or task.deadline_ms <= now_ms:
                return False
            pending = [r for r in self._active.values() if r.node_id == worker.node_id]
            latest = worker.history[-1]
            if (
                latest.queue_depth is None
                or latest.available_memory_bytes is None
                or latest.queue_depth + len(pending) >= worker.queue_limit
                or MEMORY_RESERVE
                + task.required_memory_bytes
                + sum(r.memory_bytes for r in pending)
                > latest.available_memory_bytes
            ):
                return False
            self._active[task.task_id] = Reservation(
                worker.node_id, task.required_memory_bytes, task.deadline_ms
            )
            return True

    def release(self, task_id: UUID) -> None:
        with self._lock:
            self._active.pop(task_id, None)


def _fresh(now_ms: int, sampled_at_ms: int) -> bool:
    return 0 <= now_ms - sampled_at_ms <= FRESH_MS


def forecast_cpu(history: Sequence[Reading], now_ms: int) -> float | None:
    """CPU fraction expected in five seconds, or None without a fresh sample."""
    samples = [
        (sample.timestamp_ms, sample.cpu_pct / 100)
        for sample in history
        if sample.cpu_pct is not None and _fresh(now_ms, sample.timestamp_ms)
    ]
    if not samples:
        return None
    estimate = samples[0][1]
    slope = 0.0
    for (previous_ms, previous), (at_ms, value) in pairwise(samples):
        estimate = 0.5 * value + 0.5 * estimate
        slope = 0.5 * (value - previous) / (at_ms - previous_ms) + 0.5 * slope
    # One jump is usually noise. Follow a trend only after two moves the same way.
    recent = [value for _, value in samples[-3:]]
    sustained = len(recent) == 3 and (recent[1] - recent[0]) * (recent[2] - recent[1]) > 0
    if sustained:
        estimate = recent[2] + TREND_WEIGHT * slope * FORECAST_MS
    return max(0.0, min(1.0, estimate))


def _slowdown(predicted_cpu: float) -> float:
    """Expected inference stretch once a worker is forecast to saturate."""
    return 1 + max(0.0, predicted_cpu - SATURATION_CPU) / (1 - SATURATION_CPU)


def _expects_arrival(request: PlacementRequest, worker: Worker) -> bool:
    """A tracked object is predicted to reach one of this worker's cameras."""
    hint = request.hint
    return (
        request.mode is Mode.PREDICTIVE
        and hint is not None
        and request.now_ms < hint.expires_at_ms
        and hint.confidence >= HINT_CONFIDENCE
        and hint.target_camera_id in worker.cameras
    )


def _candidate(request: PlacementRequest, worker: Worker) -> Alternative:
    task, now = request.task, request.now_ms
    sample = worker.history[-1]
    remote = worker.node_id != task.source_node
    if task.deadline_ms <= now:
        return Alternative(node_id=worker.node_id, reason="deadline_expired")
    if not worker.active or worker.draining or not _fresh(now, worker.heartbeat_ms):
        return Alternative(node_id=worker.node_id, reason="inactive_or_stale_heartbeat")
    if not _fresh(now, sample.timestamp_ms):
        return Alternative(node_id=worker.node_id, reason="stale_telemetry")
    if task.model not in worker.models or task.provider not in worker.providers:
        return Alternative(
            node_id=worker.node_id, reason="incompatible_model_or_provider"
        )
    if (
        sample.cpu_pct is None
        or sample.available_memory_bytes is None
        or sample.queue_depth is None
    ):
        return Alternative(node_id=worker.node_id, reason="missing_telemetry")
    if sample.available_memory_bytes < MEMORY_RESERVE + task.required_memory_bytes:
        return Alternative(node_id=worker.node_id, reason="insufficient_memory")
    if sample.queue_depth >= worker.queue_limit:
        return Alternative(node_id=worker.node_id, reason="queue_full")
    if remote and not task.allow_remote:
        return Alternative(node_id=worker.node_id, reason="remote_disallowed")
    transfer_ms = 0
    if remote:
        if task.payload_ref and task.payload_ref not in worker.payload_refs:
            return Alternative(node_id=worker.node_id, reason="payload_unavailable")
        if worker.rtt_ms is None or (
            task.payload_bytes and worker.goodput_bytes_per_s is None
        ):
            return Alternative(node_id=worker.node_id, reason="link_unavailable")
        transfer_ms = worker.rtt_ms + ceil(
            task.payload_bytes * 1000 / (worker.goodput_bytes_per_s or 1)
        )
    current_cpu = sample.cpu_pct / 100
    predicted_cpu = forecast_cpu(worker.history, now)
    # Keep one slot free on the worker whose camera is about to become busy.
    hint_applied = _expects_arrival(request, worker)
    jobs = 1 + sample.queue_depth + (1 if hint_applied else 0)
    stretch = _slowdown(predicted_cpu) if request.mode is Mode.PREDICTIVE else 1.0
    completion = (
        ceil(jobs * worker.inference_ms * stretch) + worker.warmup_ms + transfer_ms
    )
    remaining = task.deadline_ms - now
    if completion > remaining:
        return Alternative(node_id=worker.node_id, reason="deadline_infeasible")
    memory = task.required_memory_bytes / (
        sample.available_memory_bytes - MEMORY_RESERVE or 1
    )
    normalized_completion = completion / remaining
    transfer = transfer_ms / remaining
    score = (
        0.45 * normalized_completion
        + 0.25 * predicted_cpu
        + 0.15 * memory
        + 0.15 * transfer
    )
    return Alternative(
        node_id=worker.node_id,
        reason="eligible",
        scores=ScoreComponents(
            completion_ms=completion,
            normalized_completion=normalized_completion,
            current_cpu=current_cpu,
            predicted_cpu=predicted_cpu,
            memory_pressure=memory,
            transfer_cost=transfer,
            hint_applied=hint_applied,
            score=score,
        ),
    )


def place(
    request: PlacementRequest, reservations: ReservationStore
) -> PlacementDecision:
    """Rank eligible workers, then reserve one before returning a placement."""
    workers = {worker.node_id: worker for worker in request.workers}
    alternatives = {
        node: _candidate(request, workers[node]) for node in sorted(workers)
    }
    ranked = [candidate for candidate in alternatives.values() if candidate.scores]
    local = alternatives.get(request.task.source_node)
    if request.mode is Mode.PREDICTIVE and local and local.scores:
        for candidate in ranked[:]:
            if candidate is local:
                continue
            previous_ms = request.task.previous_assignment_ms
            in_cooldown = (
                previous_ms is not None and request.now_ms - previous_ms < COOLDOWN_MS
            )
            improves = (
                candidate.scores.completion_ms <= 0.85 * local.scores.completion_ms
            )
            if in_cooldown or not improves:
                reason = "cooldown" if in_cooldown else "insufficient_benefit"
                alternatives[candidate.node_id] = candidate.model_copy(
                    update={"reason": reason}
                )
                ranked.remove(candidate)
    if ranked and request.mode is Mode.STATIC:
        offset = request.rotation % len(ranked)
        ranked = ranked[offset:] + ranked[:offset]
    elif request.mode is Mode.REACTIVE:
        ranked.sort(
            key=lambda candidate: (candidate.scores.current_cpu, candidate.node_id)
        )
    else:
        ranked.sort(key=lambda candidate: (candidate.scores.score, candidate.node_id))

    chosen = None
    for candidate in ranked:
        if reservations.reserve(
            request.task, workers[candidate.node_id], request.now_ms
        ):
            chosen = candidate
            alternatives[candidate.node_id] = candidate.model_copy(
                update={"reason": "selected"}
            )
            break
        alternatives[candidate.node_id] = candidate.model_copy(
            update={"reason": "reservation_denied"}
        )
    reason = (
        "reserved"
        if chosen
        else "no_capacity_reserved"
        if ranked
        else "no_feasible_worker"
    )
    return PlacementDecision(
        decision_id=uuid4(),
        task_id=request.task.task_id,
        chosen_node=chosen.node_id if chosen else None,
        alternatives=tuple(alternatives.values()),
        score_components=chosen.scores if chosen else None,
        reason=reason,
        leader_epoch=request.leader_epoch,
        assignment_epoch=request.assignment_epoch,
        expires_at_ms=request.task.deadline_ms,
    )
