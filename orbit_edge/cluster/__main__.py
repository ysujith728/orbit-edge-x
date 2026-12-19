"""Standalone membership CLI with an isolated local demonstration."""

import argparse
import json
import os
from pathlib import Path
import time
from urllib.request import Request, urlopen

import psutil

from .http import create_server
from .identity import load_or_create_identity
from .models import Capabilities, Heartbeat, NodeRegistration
from .registry import ClusterRegistry


def _request(head: str, path: str, token: str, payload: dict, node_token: str = "") -> dict:
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if node_token:
        headers["X-Node-Token"] = node_token
    request = Request(
        head.rstrip("/") + path, data=json.dumps(payload).encode("utf-8"), headers=headers
    )
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def run_agent(args) -> dict:
    identity = load_or_create_identity(args.identity)
    registration = NodeRegistration(
        node_id=identity.node_id,
        endpoint=args.endpoint,
        capabilities=Capabilities(
            cpu_cores=psutil.cpu_count(),
            memory_bytes=psutil.virtual_memory().total,
            providers=tuple(args.provider),
            models=tuple(args.model),
        ),
        cameras=tuple(args.camera),
    )
    joined = _request(
        args.head, "/v1/nodes/register", args.join_token,
        registration.model_dump(mode="json"), identity.node_token,
    )
    session = joined["session_id"]
    state = joined["node"]
    for sequence in range(args.heartbeats):
        time.sleep(joined["heartbeat_interval_seconds"] / 2)
        state = _request(
            args.head, f"/v1/nodes/{identity.node_id}/heartbeat", identity.node_token,
            {"session_id": session, "sequence": sequence, "version": 1},
        )
    if args.drain:
        for action in ("drain", "remove"):
            state = _request(
                args.head, f"/v1/nodes/{identity.node_id}/{action}", identity.node_token,
                {"session_id": session, "version": 1},
            )
    return state


def fixture_demo() -> dict:
    instant = [0.0]
    registry = ClusterRegistry(
        "fixture-join", clock=lambda: instant[0], wall_clock_ms=lambda: int(instant[0] * 1000)
    )
    sessions = {}
    for number in range(1, 4):
        registration = NodeRegistration(
            node_id=f"fixture-{number}",
            endpoint=f"http://127.0.0.1:{8800 + number}",
            capabilities=Capabilities(
                cpu_cores=number * 2, memory_bytes=8_000_000_000, providers=("cpu",), models=(),
            ),
            cameras=(f"camera-{number}",),
        )
        token = f"fixture-token-{number}-000"
        joined = registry.register(registration, join_token="fixture-join", node_token=token)
        sessions[number] = (joined["session_id"], token)
    instant[0] = 1
    session, token = sessions[1]
    registry.heartbeat(
        "fixture-1", Heartbeat(session_id=session, sequence=0), node_token=token
    )
    session, token = sessions[2]
    registry.heartbeat(
        "fixture-2", Heartbeat(session_id=session, sequence=0), node_token=token
    )
    instant[0] = 5
    session, token = sessions[1]
    registry.heartbeat(
        "fixture-1", Heartbeat(session_id=session, sequence=1), node_token=token
    )
    instant[0] = 6
    return {
        "mode": "standalone synthetic membership fixtures; simulated clock",
        "snapshot": registry.snapshot(),
        "events": registry.events_since(0),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo")
    serve = commands.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--join-token", default=os.getenv("ORBIT_JOIN_TOKEN"))
    agent = commands.add_parser("agent")
    agent.add_argument("--head", required=True)
    agent.add_argument("--endpoint", required=True, help="Advertised peer origin")
    agent.add_argument("--join-token", default=os.getenv("ORBIT_JOIN_TOKEN"))
    agent.add_argument("--identity", type=Path, default=Path("runtime/worker-identity.sqlite3"))
    agent.add_argument("--camera", action="append", default=[])
    agent.add_argument("--provider", action="append", default=["cpu"])
    agent.add_argument("--model", action="append", default=[])
    agent.add_argument("--heartbeats", type=int, default=3)
    agent.add_argument("--drain", action="store_true")
    args = parser.parse_args()
    if args.command == "demo":
        print(json.dumps(fixture_demo(), indent=2))
        return
    if not args.join_token:
        parser.error("set ORBIT_JOIN_TOKEN or supply --join-token")
    if args.command == "serve":
        with create_server(args.host, args.port, ClusterRegistry(args.join_token)) as server:
            print(f"Standalone registry listening on {args.host}:{server.server_port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                return
    else:
        if args.heartbeats < 0:
            parser.error("heartbeats must be nonnegative")
        print(json.dumps(run_agent(args), indent=2))


if __name__ == "__main__":
    main()
