"""Synthetic inputs for comparing the three placement policies."""

from uuid import UUID

from orbit_edge.scheduler.models import PlacementRequest, Reading, Task, Worker


def example() -> PlacementRequest:
    history = (5_000, 7_000, 9_000)
    workers = tuple(
        Worker(
            node_id=node,
            heartbeat_ms=9_000,
            models={"fixture"},
            providers={"cpu"},
            history=tuple(
                Reading(
                    timestamp_ms=stamp,
                    cpu_pct=cpu,
                    available_memory_bytes=2**30,
                    queue_depth=0,
                )
                for stamp, cpu in zip(history, values)
            ),
            inference_ms=100,
            rtt_ms=5,
        )
        for node, values in [("worker-a", (10, 25, 40)), ("worker-b", (51, 50, 49))]
    )
    return PlacementRequest(
        now_ms=10_000,
        task=Task(
            task_id=UUID(int=1),
            source_node="head",
            model="fixture",
            provider="cpu",
            deadline_ms=11_000,
            required_memory_bytes=2**20,
        ),
        workers=workers,
        leader_epoch=1,
        assignment_epoch=1,
    )
