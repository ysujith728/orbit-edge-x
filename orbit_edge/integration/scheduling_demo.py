"""Run the real dashboard protocol with two explicitly synthetic workers."""

import argparse
import asyncio
import os
from datetime import UTC, datetime
from secrets import token_urlsafe
from time import time_ns
from uuid import uuid4

from aiohttp import web

from orbit_edge.cluster.models import Heartbeat, NodeRegistration
from orbit_edge.cluster.registry import ClusterRegistry
from orbit_edge.integration.dashboard_http import create_dashboard_app
from orbit_edge.integration.scheduling_view import SchedulingView
from orbit_edge.scheduler.models import Task
from shared.telemetry import RuntimeTelemetry


def now_ms() -> int:
    return time_ns() // 1_000_000


def registration(node: str) -> NodeRegistration:
    return NodeRegistration.model_validate(
        {
            "node_id": node,
            "endpoint": "http://127.0.0.1:8766"
            if node == "worker-a"
            else "http://127.0.0.1:8767",
            "capabilities": {
                "cpu_cores": 4,
                "memory_bytes": 2**32,
                "providers": ["cpu"],
                "models": ["fixture"],
            },
            "cameras": [f"{node}-camera"],
        }
    )


def measurement(
    node: str, stamp: int, sequence: int, *, cpu: float, queue: int
) -> RuntimeTelemetry:
    return RuntimeTelemetry(
        node_id=node,
        timestamp=datetime.fromtimestamp(stamp / 1000, UTC),
        event_id=uuid4(),
        sample_seq=sequence,
        cpu_percent=cpu,
        available_memory_mb=2000,
        memory_percent=50,
        resource_score=0.6 * (1 - cpu / 100) + 0.2,
        queue_depth=queue,
        inference_ms=50,
        rtt_ms=5,
    )


def demo_task(stamp: int) -> Task:
    return Task(
        task_id=uuid4(),
        source_node="worker-a",
        model="fixture",
        provider="cpu",
        deadline_ms=stamp + 1500,
        required_memory_bytes=128 * 1024**2,
    )


async def scenario(view, join_token):
    registry = view.registry
    tokens = {node: token_urlsafe() for node in ("worker-a", "worker-b")}
    sessions = {}
    for seq in range(1, 1_000_000_000):
        phase = (seq - 1) % 8
        current = now_ms()
        for node, token in tokens.items():
            if node == "worker-b" and phase not in (1, 2, 3):
                continue
            if node not in sessions or (node == "worker-b" and phase == 1):
                result = registry.register(
                    registration(node), join_token=join_token, node_token=token
                )
                sessions[node] = result["session_id"]
                view.reset_worker_session(node)
            registry.heartbeat(
                node,
                Heartbeat.model_validate(
                    {"session_id": sessions[node], "sequence": seq}
                ),
                node_token=token,
            )
            pressure = node == "worker-a" and phase != 0
            view.ingest(
                measurement(
                    node,
                    current,
                    seq,
                    cpu=90 if pressure else 30,
                    queue=5 if pressure else 0,
                ),
                now_ms(),
            )
        decision = view.schedule(
            demo_task(now_ms()), now_ms(), leader_epoch=1, assignment_epoch=seq
        )
        print(
            f"synthetic placement {decision.decision_id}: {decision.chosen_node}",
            flush=True,
        )
        # The demo does not execute tasks. It cancels the reservation after reporting it.
        view.reservations.release(decision.task_id)
        await asyncio.sleep(2)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--dashboard-origin", default="http://127.0.0.1:5173")
    parser.add_argument(
        "--worker-input",
        action="store_true",
        help="accept local authenticated worker telemetry",
    )
    args = parser.parse_args()
    join = (
        os.environ.get("ORBIT_TESTBED_JOIN_TOKEN")
        if args.worker_input
        else token_urlsafe()
    )
    if not join:
        parser.error("worker input requires ORBIT_TESTBED_JOIN_TOKEN")
    view = SchedulingView(ClusterRegistry(join, node_limit=256))
    app = create_dashboard_app(
        view,
        dashboard_origin=args.dashboard_origin,
        allow_worker_input=args.worker_input,
    )

    async def synthetic_worker_lifecycle(_app):
        task = asyncio.create_task(scenario(view, join))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    if not args.worker_input:
        app.cleanup_ctx.append(synthetic_worker_lifecycle)
    web.run_app(app, host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
