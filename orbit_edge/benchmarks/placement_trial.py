"""Matched synthetic trials for the four Review release baselines."""

from collections import deque
from dataclasses import dataclass
from random import Random
from time import perf_counter_ns
from uuid import UUID

from orbit_edge.policy.adaptive import AdaptivePolicy, PolicyConfig, Pressure, Profile
from orbit_edge.scheduler.models import Mode, PlacementRequest, Reading, Task, Worker
from orbit_edge.scheduler.placement import MemoryReservations, place

MODES = ("central", "independent", "static", "predictive")
SCENARIOS = ("nominal", "worker-outage")
PAYLOAD_BYTES = 45_000
GOODPUT_BYTES_S = 3_000_000
LINK_MS = 15
QUEUE_LIMIT = 16
DEADLINE_MS = 650
PROFILE_CONFIG = PolicyConfig(
    profiles=(
        Profile(profile_id="low", quality=0.75, calibrated_latency_ms=65),
        Profile(profile_id="medium", quality=0.84, calibrated_latency_ms=115),
        Profile(profile_id="high", quality=0.92, calibrated_latency_ms=185),
    ),
    min_quality=0.75,
    latency_budget_ms=240,
)


@dataclass(frozen=True)
class Job:
    task_id: UUID
    arrival_ms: int
    source_node: str
    work_factor: float


def workload(seed: int, count: int, workers: int) -> tuple[Job, ...]:
    random = Random(seed)
    now = 10_000
    jobs = []
    for _ in range(count):
        now += random.randint(65, 145)
        source = random.randrange(workers)
        if random.random() < 0.5:
            source = 0
        jobs.append(
            Job(
                UUID(int=random.getrandbits(128)),
                now,
                f"worker-{source}",
                random.uniform(0.8, 1.2),
            )
        )
    return tuple(jobs)


@dataclass(frozen=True)
class Outcome:
    task_id: str
    arrival_ms: int
    source_node: str
    chosen_node: str | None
    modeled_completion_ms: int | None
    modeled_payload_bytes: int
    assumed_quality: float | None
    allocator_wall_us: float
    reason: str


def run_trial(
    jobs: tuple[Job, ...], worker_count: int, mode: str, scenario: str
) -> list[Outcome]:
    if not jobs or worker_count < 1 or mode not in MODES or scenario not in SCENARIOS:
        raise ValueError(
            "a workload, supported topology, mode and scenario are required"
        )
    nodes = [f"worker-{index}" for index in range(worker_count)]
    pool = [*nodes, "central"]
    queues: dict[str, deque[int]] = {node: deque() for node in pool}
    histories: dict[str, deque[Reading]] = {node: deque(maxlen=6) for node in nodes}
    controllers = {
        node: AdaptivePolicy(PROFILE_CONFIG, f"camera-{node}", 1) for node in nodes
    }
    profiles = {profile.profile_id: profile for profile in PROFILE_CONFIG.profiles}
    reservations = MemoryReservations()
    outcomes = []
    for index, job in enumerate(jobs):
        now = job.arrival_ms
        for queue in queues.values():
            while queue and queue[0] <= now:
                queue.popleft()
        unavailable = (
            scenario == "worker-outage" and len(jobs) // 3 <= index < len(jobs) // 2
        )
        estimates = {"central": (165, profiles["high"].quality)}
        workers = []
        started = perf_counter_ns()
        for ordinal, node in enumerate(nodes):
            queued = len(queues[node])
            # External pressure is identical for all modes. Queueing depends on the mode.
            external_pressure = (
                min(0.96, 0.31 + 0.02 * (index % 32)) if ordinal == 0 else 0.40
            )
            pressure = min(1.0, external_pressure + 0.06 * queued)
            profile = profiles["high"]
            if mode == "predictive":
                observation = Pressure(
                    timestamp_ms=now,
                    cpu=pressure,
                    queue_depth=queued,
                    inference_ms=round((1 + queued) * profile.calibrated_latency_ms),
                )
                profile = profiles[
                    controllers[node].observe(observation, now).profile_id
                ]
            duration = max(
                1,
                round(
                    profile.calibrated_latency_ms
                    * (1 + 0.10 * ordinal)
                    * job.work_factor
                ),
            )
            estimates[node] = duration, profile.quality
            histories[node].append(
                Reading(
                    timestamp_ms=now,
                    cpu_pct=100 * pressure,
                    available_memory_bytes=2**30,
                    queue_depth=queued,
                )
            )
            if mode in {"static", "predictive"}:
                workers.append(
                    Worker(
                        node_id=node,
                        heartbeat_ms=now,
                        active=not (unavailable and ordinal == 0),
                        providers={"cpu"},
                        models={"fixture"},
                        history=tuple(histories[node]),
                        inference_ms=duration,
                        rtt_ms=LINK_MS,
                        goodput_bytes_per_s=GOODPUT_BYTES_S,
                        queue_limit=QUEUE_LIMIT,
                    )
                )

        if workers:
            result = place(
                PlacementRequest(
                    now_ms=now,
                    workers=workers,
                    mode=Mode(mode),
                    rotation=index,
                    task=Task(
                        task_id=job.task_id,
                        source_node=job.source_node,
                        model="fixture",
                        provider="cpu",
                        deadline_ms=now + DEADLINE_MS,
                        required_memory_bytes=2**20,
                        payload_bytes=PAYLOAD_BYTES,
                    ),
                    leader_epoch=1,
                    assignment_epoch=index + 1,
                ),
                reservations,
            )
            chosen, reason = result.chosen_node, result.reason
            # The simulation queue takes ownership after placement.
            reservations.release(job.task_id)
        else:
            chosen = "central" if mode == "central" else job.source_node
            reason = "baseline_route"

        latency = quality = None
        payload = 0
        if chosen is not None:
            if unavailable and chosen == "worker-0":
                chosen, reason = None, "worker_unavailable"
            else:
                queue = queues[chosen]
                transfer = (
                    LINK_MS + PAYLOAD_BYTES * 1000 // GOODPUT_BYTES_S
                    if chosen != job.source_node
                    else 0
                )
                duration, quality = estimates[chosen]
                done = max(queue[-1] if queue else now, now + transfer) + duration
                if len(queue) >= QUEUE_LIMIT or done - now > DEADLINE_MS:
                    chosen, quality, reason = None, None, "queue_or_deadline_limit"
                else:
                    queue.append(done)
                    latency = done - now
                    payload = PAYLOAD_BYTES if transfer else 0
        outcomes.append(
            Outcome(
                str(job.task_id),
                now,
                job.source_node,
                chosen,
                latency,
                payload,
                quality,
                (perf_counter_ns() - started) / 1000,
                reason,
            )
        )
    return outcomes
