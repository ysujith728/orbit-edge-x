"""Exercise INT-02 with a Head and two real loopback worker subprocesses."""

import argparse
import asyncio
import json
import os
import platform
import secrets
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic, time_ns
from uuid import uuid4

from aiohttp import ClientSession, ClientTimeout, web

from orbit_edge.cluster.registry import ClusterRegistry
from orbit_edge.integration.dashboard_http import create_dashboard_app
from orbit_edge.integration.scheduling_view import SchedulingView
from orbit_edge.scheduler.models import PlacementDecision


async def run() -> dict:
    join = secrets.token_urlsafe()
    registry = ClusterRegistry(join)
    view = SchedulingView(registry)
    runner = web.AppRunner(create_dashboard_app(view, allow_worker_input=True))
    await runner.setup()
    workers = []

    async def spawn_worker(node: str, *, pressure: bool):
        args = [
            "--node-id",
            node,
            "--head-port",
            str(port),
            "--worker-port",
            "8766" if node == "acceptance-a" else "8767",
            "--samples",
            "12",
        ]
        if pressure:
            args += ["--fixture-backlog", "6", "--fixture-size", "1024"]
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "orbit_edge.integration.scheduling_worker",
            *args,
            env=os.environ
            | {
                "ORBIT_TESTBED_JOIN_TOKEN": join,
                "ORBIT_TESTBED_NODE_TOKEN": credentials[node],
            },
            stdout=asyncio.subprocess.PIPE,
        )
        workers.append(process)
        return process

    try:
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        _, port = runner.addresses[0]
        origin = f"http://127.0.0.1:{port}"
        credentials = {
            node: secrets.token_urlsafe() for node in ("acceptance-a", "acceptance-b")
        }
        await spawn_worker("acceptance-a", pressure=True)
        peer = await spawn_worker("acceptance-b", pressure=False)

        async with ClientSession(timeout=ClientTimeout(total=5)) as client:

            async def snapshot():
                async with client.get(f"{origin}/v1/snapshot") as response:
                    response.raise_for_status()
                    return await response.json()

            async def wait_for_state(predicate):
                end = monotonic() + 12
                while monotonic() < end:
                    state = await snapshot()
                    if predicate(state["nodes"]):
                        return state
                    await asyncio.sleep(0.1)
                raise RuntimeError(
                    "cluster did not reach expected membership or telemetry state"
                )

            async def placement():
                async with client.post(
                    f"{origin}/v1/placement",
                    json={
                        "task_id": str(uuid4()),
                        "source_node": "acceptance-a",
                        "provider": "cpu",
                        "model": "fixture",
                        "deadline_ms": time_ns() // 1_000_000 + 1500,
                        "required_memory_bytes": 1024**2,
                    },
                    headers={"Authorization": f"Bearer {join}"},
                ) as response:
                    response.raise_for_status()
                    return PlacementDecision.model_validate(await response.json())

            live = await wait_for_state(
                lambda nodes: (
                    len(nodes) == 2
                    and all(n["telemetry"] and n["last_sequence"] >= 1 for n in nodes)
                )
            )
            async with client.ws_connect(f"{origin}/v1/events/live") as socket:
                selected = await placement()
                if selected.chosen_node != "acceptance-b":
                    raise RuntimeError(
                        f"expected healthy peer to take work: {selected}"
                    )
                async with asyncio.timeout(5):
                    while True:
                        delta = await socket.receive_json()
                        if delta.get("activity", {}).get("id") == str(
                            selected.decision_id
                        ):
                            break
            ack = json.loads(await asyncio.wait_for(peer.stdout.readline(), timeout=2))
            if not (ack["accepted"] and ack["schema_version"] == 1):
                raise RuntimeError(
                    "worker did not receive a versioned telemetry acknowledgement"
                )
            peer.terminate()
            await peer.wait()
            stopped = monotonic()
            await wait_for_state(
                lambda nodes: any(
                    n["node_id"] == "acceptance-b" and n["status"] == "offline"
                    for n in nodes
                )
            )
            stale_observed_ms = round((monotonic() - stopped) * 1000)
            await wait_for_state(
                lambda nodes: any(
                    n["node_id"] == "acceptance-a" and n["status"] == "active"
                    for n in nodes
                )
            )
            degraded = await placement()
            rejected = next(
                a for a in degraded.alternatives if a.node_id == "acceptance-b"
            )
            if (
                degraded.chosen_node != "acceptance-a"
                or rejected.reason != "inactive_or_stale_heartbeat"
            ):
                raise RuntimeError(f"offline peer was not excluded: {degraded}")
            async with client.ws_connect(f"{origin}/v1/events/live"):
                restored = await snapshot()
            if not any(
                item["id"] == str(degraded.decision_id) for item in restored["activity"]
            ):
                raise RuntimeError("fresh snapshot did not contain correlated decision")
            await spawn_worker("acceptance-b", pressure=False)
            recovered = await wait_for_state(
                lambda nodes: any(
                    n["node_id"] == "acceptance-b"
                    and n["status"] == "active"
                    and n["telemetry"]
                    for n in nodes
                )
            )
            return {
                "mode": "single physical host; two loopback worker subprocesses; synthetic pixel workload",
                "utc": datetime.now(UTC).isoformat(),
                "python": platform.python_version(),
                "platform": platform.platform(),
                "processor": platform.processor(),
                "revisions": {"head": revision(), "workers": revision()},
                "telemetry_ack": ack,
                "live_workers": live["nodes"],
                "placement": selected.model_dump(mode="json"),
                "offline_observed_after_stop_ms": stale_observed_ms,
                "degraded_placement": degraded.model_dump(mode="json"),
                "reconnected_sequence": restored["sequence"],
                "rejoined": next(
                    n for n in recovered["nodes"] if n["node_id"] == "acceptance-b"
                ),
            }
    finally:
        for process in workers:
            if process.returncode is None:
                process.terminate()
        await asyncio.gather(*(process.wait() for process in workers))
        await runner.cleanup()


def revision() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = asyncio.run(run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"INT-02 acceptance evidence saved to {args.output}")


if __name__ == "__main__":
    main()
