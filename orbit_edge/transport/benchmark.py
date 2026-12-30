"""Send identical metadata by HTTP and through a real NanoMQ broker, then compare.

    docker run -d --rm --name orbit-nanomq -p 127.0.0.1:1883:1883 emqx/nanomq:0.25.7
    python -m orbit_edge.transport.benchmark --events 1000 --trials 3
"""

from __future__ import annotations

import argparse
import json
import platform
import time
from datetime import UTC, datetime
from statistics import median
from threading import Condition, Thread
from uuid import uuid4

from .fixtures import v1_detection_event_dict
from .http import HttpTransportClient, PeerServerState, create_server
from .models import canonical_json_bytes
from .mqtt_client import PahoPublisher, connect
from .nanomq import NanoMqMetadataAdapter


def _events(count: int) -> list[dict]:
    template = v1_detection_event_dict()
    return [{**template, "event_id": str(uuid4())} for _ in range(count)]


def _summary(durations: list[float], delivered: int, events: list[dict], total_s: float) -> dict:
    ordered = sorted(durations)
    return {
        "sent": len(events),
        "delivered_unique": delivered,
        "ack_p50_ms": round(median(ordered), 3),
        "ack_p95_ms": round(ordered[max(0, -(-95 * len(ordered) // 100) - 1)], 3),
        "events_per_second": round(len(events) / total_s, 1),
        "payload_bytes": sum(len(canonical_json_bytes(event)) for event in events),
    }


def http_trial(events: list[dict]) -> dict:
    state = PeerServerState(token="benchmark", max_events=len(events))
    server = create_server("127.0.0.1", 0, state)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = HttpTransportClient(f"http://127.0.0.1:{server.server_port}", "benchmark")
        durations = []
        start = time.perf_counter()
        for event in events:
            durations.append(client.send_event(event).timing.duration_ms)
        total = time.perf_counter() - start
        return _summary(durations, state.stats()["unique_events"], events, total)
    finally:
        server.shutdown()
        server.server_close()


def nanomq_trial(events: list[dict], host: str, port: int) -> dict:
    expected = {event["event_id"] for event in events}
    received: set[str] = set()
    changed = Condition()
    subscribed = Condition()
    ready = []

    def on_message(_client, _data, message):
        with changed:
            received.add(json.loads(message.payload)["event_id"])
            changed.notify_all()

    def on_subscribe(*_):
        with subscribed:
            ready.append(True)
            subscribed.notify_all()

    subscriber = connect(host, port)
    publisher = connect(host, port)
    try:
        subscriber.on_message = on_message
        subscriber.on_subscribe = on_subscribe
        subscriber.subscribe("orbit/v1/nodes/+/tracks", qos=1)
        with subscribed:
            if not subscribed.wait_for(lambda: ready, 5):
                raise TimeoutError("broker did not confirm the subscription")
        adapter = NanoMqMetadataAdapter(PahoPublisher(publisher))
        durations = []
        start = time.perf_counter()
        for event in events:
            durations.append(adapter.publish_metadata(event, channel="tracks").duration_ms)
        total = time.perf_counter() - start
        with changed:
            changed.wait_for(lambda: expected <= received, 5)
            delivered = len(expected & received)
        return _summary(durations, delivered, events, total)
    finally:
        for client in (subscriber, publisher):
            client.disconnect()
            client.loop_stop()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=int, default=1_000)
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    args = parser.parse_args()
    if args.events < 1 or args.trials < 1:
        parser.error("events and trials must be positive")
    trials = []
    for number in range(args.trials):
        events = _events(args.events)
        runs = {
            "http": lambda batch=events: http_trial(batch),
            "nanomq": lambda batch=events: nanomq_trial(batch, args.host, args.port),
        }
        order = ["http", "nanomq"] if number % 2 == 0 else ["nanomq", "http"]
        trials.append({"order": order, **{name: runs[name]() for name in order}})
    print(json.dumps(
        {
            "mode": "real broker and HTTP, sequential sender, synthetic metadata",
            "broker": f"{args.host}:{args.port}",
            "utc": datetime.now(UTC).isoformat(timespec="seconds"),
            "platform": platform.platform(),
            "python": platform.python_version(),
            "trials": trials,
        },
        indent=2,
    ))


if __name__ == "__main__":
    main()
