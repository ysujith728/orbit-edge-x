import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from orbit_edge.cluster.models import NodeRegistration, SessionRequest
from orbit_edge.cluster.registry import ClusterRegistry
from orbit_edge.integration.scheduling_view import SchedulingView
from orbit_edge.scheduler.models import PlacementDecision, Task
from shared.telemetry import RuntimeTelemetry

START = 1_800_000_000_000


def cluster():
    elapsed = [0.0]
    registry = ClusterRegistry(
        "join-fixture",
        clock=lambda: elapsed[0],
        wall_clock_ms=lambda: START + int(elapsed[0] * 1000),
    )
    sessions = {}
    for port, node in enumerate(("left", "right"), start=8766):
        spec = NodeRegistration.model_validate(
            {
                "node_id": node,
                "endpoint": f"http://127.0.0.1:{port}",
                "capabilities": {
                    "cpu_cores": 4,
                    "memory_bytes": 2**32,
                    "providers": ["cpu"],
                    "models": ["fixture"],
                },
                "cameras": [f"{node}-camera"],
            }
        )
        sessions[node] = registry.register(
            spec,
            join_token="join-fixture",
            node_token=f"{node}-testing-credential",
        )["session_id"]
    return registry, sessions, elapsed


def sample(node, stamp, sequence=0, queue=0):
    return RuntimeTelemetry(
        node_id=node,
        timestamp=datetime.fromtimestamp(stamp / 1000, UTC),
        event_id=uuid4(),
        sample_seq=sequence,
        cpu_percent=25,
        available_memory_mb=2000,
        resource_score=0.5,
        queue_depth=queue,
        inference_ms=50,
        rtt_ms=1,
    )


def task(stamp):
    return Task(
        task_id=uuid4(),
        source_node="left",
        model="fixture",
        provider="cpu",
        deadline_ms=stamp + 1200,
        required_memory_bytes=2**20,
    )


def test_membership_telemetry_task_and_dashboard_ids_and_failure():
    registry, sessions, elapsed = cluster()
    view = SchedulingView(registry)
    assert view.ingest(sample("left", START, queue=6), START)
    assert view.ingest(sample("right", START), START)
    assert not view.ingest(sample("right", START), START)
    assert not view.ingest(sample("unregistered", START), START)
    cursor = view.snapshot(START)["sequence"]
    assigned = view.schedule(task(START), START, leader_epoch=1, assignment_epoch=1)
    assert assigned.chosen_node == "right"
    (event,) = view.events_after(cursor, START)
    assert event["activity"]["id"] == str(assigned.decision_id)
    assert str(assigned.task_id) in event["activity"]["detail"]

    registry.drain(
        "right",
        SessionRequest.model_validate({"session_id": sessions["right"]}),
        node_token="right-testing-credential",
    )
    drained = view.schedule(task(START), START, leader_epoch=1, assignment_epoch=2)
    assert drained.chosen_node == "left"
    assert (
        "right: inactive_or_stale_heartbeat"
        in view.snapshot(START)["activity"][-1]["detail"]
    )
    elapsed[0] = 7
    failed = view.schedule(
        task(START + 7000), START + 7000, leader_epoch=1, assignment_epoch=3
    )
    assert failed.chosen_node is None
    assert {node["status"] for node in view.snapshot(START + 7000)["nodes"]} == {
        "offline"
    }


def test_loopback_snapshot_stream_and_reconnect():
    pytest.importorskip("aiohttp")
    from aiohttp import ClientSession, web

    from orbit_edge.integration.dashboard_http import create_dashboard_app

    async def exercise():
        registry, sessions, _ = cluster()
        view = SchedulingView(registry)
        app = create_dashboard_app(
            view, clock_ms=lambda: START, allow_worker_input=True
        )
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        host, port = runner.addresses[0]
        url = f"http://{host}:{port}"
        try:
            async with ClientSession() as client:
                async with client.ws_connect(f"{url}/v1/events/live") as socket:
                    async with client.get(f"{url}/v1/snapshot") as response:
                        snap = await response.json()
                    assert len(snap["nodes"]) == 2
                    assert snap["schema_version"] == 1
                    telemetry = sample("right", START)
                    envelope = {
                        "heartbeat": {"session_id": sessions["right"], "sequence": 0},
                        "telemetry": telemetry.model_dump(mode="json"),
                    }
                    worker = {"Authorization": "Bearer right-testing-credential"}
                    async with client.post(
                        f"{url}/v1/telemetry", json=envelope, headers=worker
                    ) as response:
                        assert response.status == 200
                        assert (await response.json())["event_id"] == str(
                            telemetry.event_id
                        )
                    async with client.post(
                        f"{url}/v1/telemetry", json=envelope, headers=worker
                    ) as response:
                        assert response.status == 409
                    async with client.post(
                        f"{url}/v1/placement",
                        json=task(START).model_dump(mode="json"),
                        headers={"Authorization": "Bearer join-fixture"},
                    ) as response:
                        assert response.status == 200
                        expected = PlacementDecision.model_validate(
                            await response.json()
                        )
                    update = await socket.receive_json(timeout=2)
                    event = await socket.receive_json(timeout=2)
                    assert update["sequence"] == snap["sequence"] + 1
                    assert event["activity"]["id"] == str(expected.decision_id)
                async with client.ws_connect(f"{url}/v1/events/live"):
                    async with client.get(f"{url}/v1/snapshot") as response:
                        restored = await response.json()
                    assert restored["activity"][-1]["id"] == str(expected.decision_id)
                    assert restored["sequence"] == event["sequence"]
        finally:
            await runner.cleanup()

    asyncio.run(exercise())
