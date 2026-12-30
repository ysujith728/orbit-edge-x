"""Standalone CLI for CORE-04 transport and peer execution."""

from __future__ import annotations

import argparse
import json
import os
from threading import Thread

from .fixtures import (
    FIXTURE_TOKEN,
    FakeMqttPublisher,
    peer_task_fixture,
    starter_detection_event,
    v1_detection_event_dict,
)
from .http import HttpTransportClient, PeerServerState, create_server
from .models import UnsupportedCapabilityError
from .nanomq import NanoMqMetadataAdapter


def run_demo() -> int:
    state = PeerServerState(
        token=FIXTURE_TOKEN,
        supported_capabilities=("fixture_echo",),
    )
    server = create_server("127.0.0.1", 0, state)
    host, port = server.server_address
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = HttpTransportClient(f"http://{host}:{port}", FIXTURE_TOKEN, timeout_s=2.0)

        starter_ev = starter_detection_event()
        first = client.send_event(starter_ev)
        dup = client.send_event(starter_ev)
        v1_ev = v1_detection_event_dict()
        v1_ack = client.send_event(v1_ev)

        task_delivery = client.submit_task(peer_task_fixture(payload_bytes=b"synthetic-crop"))

        rejected_capability = None
        try:
            client.submit_task(peer_task_fixture(task_id="44444444-4444-4444-8444-444444444444", capability="gpu_yolo"))
        except UnsupportedCapabilityError as exc:
            rejected_capability = str(exc)

        fake_broker = FakeMqttPublisher()
        nanomq = NanoMqMetadataAdapter(fake_broker, qos=1, simulated_broker=True)
        mqtt_record = nanomq.publish_metadata(v1_ev, channel="tracks")

        summary = {
            "component": "CORE-04 transport-peer",
            "mode": "loopback-http-fixture-plus-simulated-nanomq",
            "starter_event_ack": first.model_dump(mode="json"),
            "duplicate_event_ack": dup.model_dump(mode="json"),
            "v1_detection_event_ack": v1_ack.model_dump(mode="json"),
            "task_delivery": task_delivery.model_dump(mode="json"),
            "unsupported_capability_rejected": rejected_capability,
            "nanomq_simulated_publish": mqtt_record.model_dump(mode="json"),
            "receiver_stats": state.stats(),
        }
        print(json.dumps(summary, indent=2))
        return 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def run_serve(host: str, port: int, capabilities: list[str], delay_ms: float) -> int:
    token = os.environ.get("ORBIT_TRANSPORT_TOKEN", "")
    if not token:
        raise SystemExit("ORBIT_TRANSPORT_TOKEN environment variable is required")
    state = PeerServerState(
        token=token,
        supported_capabilities=tuple(capabilities),
        artificial_delay_s=delay_ms / 1000.0,
    )
    server = create_server(host, port, state)
    actual_host, actual_port = server.server_address
    print(json.dumps({"status": "listening", "host": actual_host, "port": actual_port}), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="CORE-04 transport and peer CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="Run standalone loopback HTTP + simulated NanoMQ fixture demo")
    serve = sub.add_parser("serve", help="Run standalone HTTP event/task peer server")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8766)
    serve.add_argument("--capability", action="append", default=["fixture_echo"])
    serve.add_argument("--delay-ms", type=float, default=0.0)
    args = parser.parse_args()
    if args.command == "demo":
        return run_demo()
    return run_serve(args.host, args.port, args.capability, args.delay_ms)


if __name__ == "__main__":
    raise SystemExit(main())
