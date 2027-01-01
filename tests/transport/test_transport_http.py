"""Integration-style unit tests for CORE-04 HTTP transport (C04-T01/T02/T03)."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import subprocess
import sys
from threading import Thread
import pytest

from orbit_edge.transport import (
    AuthenticationError,
    ConflictError,
    CorrelationMismatchError,
    DeadlineExceededError,
    HttpTransportClient,
    PayloadTooLargeError,
    PeerServerState,
    TaskStatus,
    TransportTimeoutError,
    TransportUnavailableError,
    UnsupportedCapabilityError,
    create_server,
)
from orbit_edge.transport.fixtures import (
    FIXTURE_TOKEN,
    peer_task_fixture,
    starter_detection_event,
    v1_detection_event_dict,
)
from orbit_edge.transport.models import now_ms


def _start_server(state: PeerServerState):
    server = create_server("127.0.0.1", 0, state)
    host, port = server.server_address
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://{host}:{port}"


def test_http_event_dedup_conflict_auth_and_limits():
    state = PeerServerState(token=FIXTURE_TOKEN, max_body_bytes=2048, max_events=2)
    server, thread, url = _start_server(state)
    try:
        client = HttpTransportClient(url, FIXTURE_TOKEN, max_body_bytes=2048)

        event = starter_detection_event()
        first = client.send_event(event)
        assert first.ack.accepted is True
        assert first.ack.duplicate is False
        assert first.timing.attempts == 1
        assert first.timing.rtt_ms is not None and first.timing.rtt_ms >= 0

        dup = client.send_event(event)
        assert dup.ack.accepted is True
        assert dup.ack.duplicate is True

        # Same event_id with altered payload -> 409 conflict
        tampered = {**event.to_dict(), "bright_pixels": 999}
        with pytest.raises(ConflictError):
            client.send_event(tampered)

        # Bad bearer token -> 401
        bad_client = HttpTransportClient(url, "wrong-token")
        with pytest.raises(AuthenticationError):
            bad_client.send_event(v1_detection_event_dict())

        # Oversized event rejected by server when client limit is higher
        big_event = {**v1_detection_event_dict("55555555-5555-4555-8555-555555555555"), "blob": "x" * 3000}
        with pytest.raises(PayloadTooLargeError):
            HttpTransportClient(url, FIXTURE_TOKEN, max_body_bytes=10_000).send_event(big_event)

        # Oversized event rejected client-side before sending
        with pytest.raises(PayloadTooLargeError):
            client.send_event(big_event)

        # Bounded cache evicts oldest when exceeding max_events=2
        client.send_event(v1_detection_event_dict("66666666-6666-4666-8666-666666666666"))
        client.send_event(v1_detection_event_dict("77777777-7777-4777-8777-777777777777"))
        stats = state.stats()
        assert stats["unique_events"] == 2
        assert stats["evicted_events"] == 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_http_task_execution_idempotency_epoch_capability_and_expiry():
    calls = {"count": 0}

    def executor(task):
        calls["count"] += 1
        return {"echo_ref": task.payload_ref, "bytes": len(task.decoded_payload_bytes() or b"")}

    state = PeerServerState(
        token=FIXTURE_TOKEN,
        supported_capabilities=("fixture_echo",),
        executors={"fixture_echo": executor},
        initial_epoch=2,
    )
    server, thread, url = _start_server(state)
    try:
        client = HttpTransportClient(url, FIXTURE_TOKEN)
        task = peer_task_fixture(assignment_epoch=2, payload_bytes=b"abc")
        res1 = client.submit_task(task)
        res2 = client.submit_task(task)
        assert res1.result.status is TaskStatus.SUCCEEDED
        assert res1.result.result == {"echo_ref": "fixture://frame/0007", "bytes": 3}
        assert res1.result.execution_ms is not None
        assert res2.result == res1.result
        assert calls["count"] == 1  # idempotent cached reply

        # Same task key with altered payload -> 409 conflict
        altered = peer_task_fixture(
            task_id=str(task.task_id),
            attempt=task.attempt,
            assignment_epoch=task.assignment_epoch,
            deadline_ms=task.deadline_ms,
            payload_bytes=b"different",
        )
        with pytest.raises(ConflictError):
            client.submit_task(altered)

        # Stale epoch -> 409 conflict
        stale = peer_task_fixture(
            task_id="88888888-8888-4888-8888-888888888888",
            assignment_epoch=1,
        )
        with pytest.raises(ConflictError):
            client.submit_task(stale)

        # Unsupported capability -> 422
        unsupported = peer_task_fixture(
            task_id="99999999-9999-4999-8999-999999999999",
            capability="gpu_only",
            assignment_epoch=2,
        )
        with pytest.raises(UnsupportedCapabilityError):
            client.submit_task(unsupported)

        # Already expired deadline rejected client-side
        expired = peer_task_fixture(
            task_id="aaaaaaaa-1111-4111-8111-111111111111",
            assignment_epoch=2,
            deadline_ms=now_ms() - 10,
        )
        with pytest.raises(DeadlineExceededError):
            client.submit_task(expired)

        # Expired on server side (using server clock ahead of client clock)
        status, srv_result = state.execute_task(
            peer_task_fixture(
                task_id="bbbbbbbb-1111-4111-8111-111111111111",
                assignment_epoch=2,
                deadline_ms=10,
            ).model_dump(mode="json")
        )
        assert status == 200
        assert srv_result.status is TaskStatus.EXPIRED
        assert srv_result.execution_ms is None
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_http_timeout_and_retry_against_slow_server():
    state = PeerServerState(token=FIXTURE_TOKEN, artificial_delay_s=0.25)
    server, thread, url = _start_server(state)
    try:
        client = HttpTransportClient(
            url, FIXTURE_TOKEN, timeout_s=0.05, max_retries=1, backoff_s=0.01
        )
        with pytest.raises(TransportTimeoutError):
            client.submit_task(peer_task_fixture(assignment_epoch=1))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_http_mismatched_correlation_id_rejected():
    class BadCorrelationHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            _ = self.rfile.read(length)
            payload = {
                "task_id": "00000000-0000-4000-8000-000000000000",
                "attempt": 1,
                "assignment_epoch": 1,
                "status": "succeeded",
                "result": {},
                "execution_ms": 0.1,
                "schema_version": 1,
            }
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, format, *args):  # noqa: A002
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), BadCorrelationHandler)
    host, port = server.server_address
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = HttpTransportClient(f"http://{host}:{port}", FIXTURE_TOKEN)
        with pytest.raises(CorrelationMismatchError):
            client.submit_task(peer_task_fixture(assignment_epoch=1))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_two_process_loopback_exchange():
    """C04-T02: real two-process loopback HTTP exchange."""
    env = {**os.environ, "ORBIT_TRANSPORT_TOKEN": FIXTURE_TOKEN}
    proc = subprocess.Popen(
        [sys.executable, "-m", "orbit_edge.transport", "serve", "--host", "127.0.0.1", "--port", "0"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert proc.stdout is not None
        ready_line = proc.stdout.readline()
        assert ready_line, f"server failed to start: {proc.stderr.read() if proc.stderr else ''}"
        info = json.loads(ready_line)
        client = HttpTransportClient(f"http://{info['host']}:{info['port']}", FIXTURE_TOKEN)
        ev_delivery = client.send_event(v1_detection_event_dict())
        task_delivery = client.submit_task(peer_task_fixture(payload_bytes=b"two-proc"))
        assert ev_delivery.ack.accepted is True
        assert ev_delivery.ack.duplicate is False
        assert task_delivery.result.status is TaskStatus.SUCCEEDED
        assert task_delivery.result.result["payload_bytes"] == 8
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_standalone_fault_injection_without_peer():
    """C04-T03: run client retry/failure path with no peer server running."""
    seen_attempts: list[int] = []

    def injector(operation: str, attempt: int) -> None:
        seen_attempts.append(attempt)
        if attempt == 1:
            raise TransportTimeoutError(f"injected timeout on {operation}")

    client = HttpTransportClient(
        "http://127.0.0.1:1",
        FIXTURE_TOKEN,
        timeout_s=0.1,
        max_retries=0,
        fault_injector=injector,
    )
    with pytest.raises(TransportTimeoutError):
        client.send_event(starter_detection_event())
    assert seen_attempts == [1]

    # Without injector and no peer listening, reports explicit unavailable error
    no_peer = HttpTransportClient("http://127.0.0.1:1", FIXTURE_TOKEN, timeout_s=0.1, max_retries=0)
    with pytest.raises((TransportUnavailableError, TransportTimeoutError)):
        no_peer.send_event(starter_detection_event())


def test_a_retry_of_a_running_task_waits_for_the_single_result():
    import time

    runs = []

    def slow(task):
        runs.append(task.task_id)
        time.sleep(0.4)
        return {"ok": True}

    task = peer_task_fixture()
    state = PeerServerState(token=FIXTURE_TOKEN, executors={task.capability: slow})
    answers = []
    threads = [Thread(target=lambda: answers.append(state.execute_task(task.model_dump(mode="json"))))
               for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(5)
    assert len(runs) == 1 and len(answers) == 3
    assert {result.status for _, result in answers} == {TaskStatus.SUCCEEDED}
