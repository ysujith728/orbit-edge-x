"""Send actual host telemetry with measured fixture processing over loopback."""

import argparse
import json
import os
from collections import deque
from itertools import islice
from time import perf_counter
from urllib.request import Request, urlopen

import psutil

from orbit_edge.frames import count_bright_pixels, synthetic_frame
from src.resource_management.runtime import WorkloadMetrics, periodic_samples


def post(port: int, route: str, data: dict, token: str, **extra_headers) -> dict:
    request = Request(
        f"http://127.0.0.1:{port}/v1/{route}",
        data=json.dumps(data).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            **extra_headers,
        },
    )
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node-id", required=True)
    parser.add_argument("--head-port", type=int, default=8765)
    parser.add_argument(
        "--worker-port", type=int, required=True, help="Unique logical worker endpoint"
    )
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument(
        "--fixture-backlog",
        type=int,
        choices=range(9),
        default=0,
        help="Keep this many synthetic frames queued behind the current frame",
    )
    parser.add_argument(
        "--fixture-size",
        type=int,
        choices=(64, 256, 1024),
        default=64,
        help="Synthetic square frame width and height",
    )
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")
    join_token = os.environ.get("ORBIT_TESTBED_JOIN_TOKEN")
    node_token = os.environ.get("ORBIT_TESTBED_NODE_TOKEN")
    if not join_token or not node_token:
        parser.error("set ORBIT_TESTBED_JOIN_TOKEN and ORBIT_TESTBED_NODE_TOKEN")
    registration = {
        "node_id": args.node_id,
        "endpoint": f"http://127.0.0.1:{args.worker_port}",
        "capabilities": {
            "cpu_cores": psutil.cpu_count(),
            "memory_bytes": psutil.virtual_memory().total,
            "providers": ["cpu"],
            "models": ["fixture"],
        },
        "cameras": [f"{args.node_id}-fixture-camera"],
    }
    start = perf_counter()
    session = post(
        args.head_port,
        "nodes/register",
        registration,
        join_token,
        **{"X-Node-Token": node_token},
    )
    rtt = (perf_counter() - start) * 1000

    backlog: deque[bytes] = deque()

    def fixture_workload() -> WorkloadMetrics:
        while len(backlog) <= args.fixture_backlog:
            backlog.append(
                synthetic_frame(len(backlog), args.fixture_size, args.fixture_size)
            )
        start = perf_counter()
        count_bright_pixels(backlog.popleft())
        elapsed_ms = (perf_counter() - start) * 1000
        return WorkloadMetrics(
            queue_depth=len(backlog), inference_ms=elapsed_ms, rtt_ms=rtt
        )

    for sample in islice(
        periodic_samples(args.node_id, workload=fixture_workload), args.samples
    ):
        start = perf_counter()
        reply = post(
            args.head_port,
            "telemetry",
            {
                "heartbeat": {
                    "session_id": session["session_id"],
                    "sequence": sample.sample_seq,
                    "version": 1,
                },
                "telemetry": sample.model_dump(mode="json"),
            },
            node_token,
        )
        rtt = (perf_counter() - start) * 1000
        if (
            reply["event_id"] != str(sample.event_id)
            or reply["schema_version"] != sample.schema_version
        ):
            raise RuntimeError(
                "Head acknowledgement does not match the telemetry event"
            )
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
