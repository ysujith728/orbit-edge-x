"""HTTP transport client and peer server adapter for CORE-04."""

from __future__ import annotations

from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import socket
from threading import Condition, Lock
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from orbit_edge.http_body import discard_body, read_body

from .interface import TaskExecutor
from .models import (
    DEFAULT_MAX_BODY_BYTES,
    DEFAULT_MAX_EVENTS,
    DEFAULT_MAX_TASK_PAYLOAD_BYTES,
    DEFAULT_MAX_TASK_RESULTS,
    SCHEMA_VERSION,
    AuthenticationError,
    ConflictError,
    ContractError,
    DeadlineExceededError,
    EventAck,
    EventDelivery,
    LinkTiming,
    PayloadTooLargeError,
    PeerTask,
    TaskDelivery,
    TaskResult,
    TaskStatus,
    TransportError,
    TransportTimeoutError,
    TransportUnavailableError,
    UnsupportedCapabilityError,
    UnsupportedVersionError,
    canonical_json_bytes,
    normalize_event,
    now_ms,
    parse_event_ack,
    parse_peer_task,
    parse_task_result,
    payload_sha256,
    verify_event_ack_correlation,
    verify_task_result_correlation,
)

RETRYABLE_STATUS_CODES = frozenset({502, 503, 504})


def _validate_base_url(base_url: str) -> str:
    if not isinstance(base_url, str) or not base_url:
        raise ContractError("base_url must be a non-empty HTTP(S) origin")
    parsed = urlsplit(base_url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ContractError("base_url must be an HTTP(S) origin without credentials/query/fragment")
    if parsed.port == 0:
        raise ContractError("base_url port must be positive")
    return base_url.rstrip("/")


class PeerServerState:
    """Thread-safe bounded state for a standalone CORE-04 HTTP receiver/peer."""

    def __init__(
        self,
        token: str,
        *,
        supported_capabilities: tuple[str, ...] | frozenset[str] = ("fixture_echo",),
        executors: dict[str, TaskExecutor] | None = None,
        max_body_bytes: int = DEFAULT_MAX_BODY_BYTES,
        max_task_payload_bytes: int = DEFAULT_MAX_TASK_PAYLOAD_BYTES,
        max_events: int = DEFAULT_MAX_EVENTS,
        max_task_results: int = DEFAULT_MAX_TASK_RESULTS,
        initial_epoch: int = 0,
        clock_ms: Callable[[], int] = now_ms,
        artificial_delay_s: float = 0.0,
    ) -> None:
        if not isinstance(token, str) or not token:
            raise ValueError("a nonempty bearer token is required")
        if max_body_bytes <= 0 or max_task_payload_bytes <= 0:
            raise ValueError("byte limits must be positive")
        if max_events <= 0 or max_task_results <= 0:
            raise ValueError("buffer bounds must be positive")
        if initial_epoch < 0:
            raise ValueError("initial_epoch must be non-negative")
        if artificial_delay_s < 0:
            raise ValueError("artificial_delay_s must be non-negative")

        self.token = token
        self.supported_capabilities = frozenset(supported_capabilities)
        self.executors: dict[str, TaskExecutor] = dict(executors or {})
        self.max_body_bytes = max_body_bytes
        self.max_task_payload_bytes = max_task_payload_bytes
        self.max_events = max_events
        self.max_task_results = max_task_results
        self.clock_ms = clock_ms
        self.artificial_delay_s = artificial_delay_s

        self._lock = Lock()
        self._finished = Condition(self._lock)
        self._running: dict[tuple[str, int, int], str] = {}
        self._current_epoch = initial_epoch
        self._events: OrderedDict[str, tuple[str, dict[str, Any]]] = OrderedDict()
        self._tasks: OrderedDict[tuple[str, int, int], tuple[str, TaskResult]] = OrderedDict()
        self.evicted_events = 0
        self.evicted_tasks = 0

    def authorize(self, authorization_header: str) -> None:
        scheme, separator, token = authorization_header.partition(" ")
        if not separator or scheme.lower() != "bearer":
            raise AuthenticationError("missing or malformed bearer token")
        if not hmac.compare_digest(token.encode("utf-8"), self.token.encode("utf-8")):
            raise AuthenticationError("invalid bearer token")

    def receive_event(self, raw_payload: Any) -> tuple[int, EventAck]:
        event_id, normalized = normalize_event(raw_payload)
        digest = payload_sha256(normalized)
        with self._lock:
            existing = self._events.get(event_id)
            if existing is not None:
                existing_digest, _ = existing
                if existing_digest != digest:
                    raise ConflictError(f"event_id {event_id} reused with different payload")
                return 200, EventAck(event_id=event_id, accepted=True, duplicate=True)

            self._events[event_id] = (digest, normalized)
            if len(self._events) > self.max_events:
                self._events.popitem(last=False)
                self.evicted_events += 1
            return 201, EventAck(event_id=event_id, accepted=True, duplicate=False)

    def execute_task(self, raw_payload: Any) -> tuple[int, TaskResult]:
        task = parse_peer_task(raw_payload)
        if task.capability not in self.supported_capabilities:
            raise UnsupportedCapabilityError(f"unsupported capability: {task.capability}")

        decoded = task.decoded_payload_bytes()
        if decoded is not None and len(decoded) > self.max_task_payload_bytes:
            raise PayloadTooLargeError(
                f"task payload exceeds {self.max_task_payload_bytes} bytes"
            )

        key = (str(task.task_id), task.attempt, task.assignment_epoch)
        fingerprint = task.fingerprint()

        with self._lock:
            if task.assignment_epoch < self._current_epoch:
                raise ConflictError(
                    f"stale assignment_epoch {task.assignment_epoch} < {self._current_epoch}"
                )
            # A retry of a task that is still running waits for that one result.
            while key in self._running:
                if self._running[key] != fingerprint:
                    raise ConflictError(f"task key {key} reused with different request content")
                self._finished.wait()
            if task.assignment_epoch < self._current_epoch:
                raise ConflictError(
                    f"stale assignment_epoch {task.assignment_epoch} < {self._current_epoch}"
                )
            existing = self._tasks.get(key)
            if existing is not None:
                existing_fp, cached_result = existing
                if existing_fp != fingerprint:
                    raise ConflictError(
                        f"task key {key} reused with different request content"
                    )
                return 200, cached_result

            if task.deadline_ms <= self.clock_ms():
                expired = TaskResult(
                    task_id=task.task_id,
                    attempt=task.attempt,
                    assignment_epoch=task.assignment_epoch,
                    status=TaskStatus.EXPIRED,
                    result=None,
                    execution_ms=None,
                    error="task deadline expired before execution",
                )
                self._store_task_result(key, fingerprint, expired)
                self._current_epoch = max(self._current_epoch, task.assignment_epoch)
                return 200, expired

            executor = self.executors.get(task.capability)
            self._running[key] = fingerprint

        try:
            return 200, self._run_task(task, key, fingerprint, executor, decoded)
        finally:
            with self._lock:
                del self._running[key]
                self._finished.notify_all()

    def _run_task(self, task, key, fingerprint, executor, decoded) -> TaskResult:
        if self.artificial_delay_s > 0:
            time.sleep(self.artificial_delay_s)

        started_ns = time.perf_counter_ns()
        try:
            if executor is not None:
                output = executor(task)
            else:
                output = {
                    "capability": task.capability,
                    "payload_ref": task.payload_ref,
                    "payload_bytes": len(decoded) if decoded is not None else 0,
                    "synthetic": True,
                }
            elapsed_ms = (time.perf_counter_ns() - started_ns) / 1_000_000.0
            result = TaskResult(
                task_id=task.task_id,
                attempt=task.attempt,
                assignment_epoch=task.assignment_epoch,
                status=TaskStatus.SUCCEEDED,
                result=output,
                execution_ms=round(elapsed_ms, 3),
            )
        except Exception as exc:  # noqa: BLE001 - isolate peer executor errors cleanly
            elapsed_ms = (time.perf_counter_ns() - started_ns) / 1_000_000.0
            result = TaskResult(
                task_id=task.task_id,
                attempt=task.attempt,
                assignment_epoch=task.assignment_epoch,
                status=TaskStatus.FAILED,
                result=None,
                execution_ms=round(elapsed_ms, 3),
                error=type(exc).__name__,
            )

        with self._lock:
            if task.assignment_epoch < self._current_epoch:
                raise ConflictError("ownership changed while the task was running")
            self._current_epoch = max(self._current_epoch, task.assignment_epoch)
            self._store_task_result(key, fingerprint, result)
        return result

    def _store_task_result(
        self, key: tuple[str, int, int], fingerprint: str, result: TaskResult
    ) -> None:
        self._tasks[key] = (fingerprint, result)
        if len(self._tasks) > self.max_task_results:
            self._tasks.popitem(last=False)
            self.evicted_tasks += 1

    def stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                "unique_events": len(self._events),
                "completed_tasks": len(self._tasks),
                "evicted_events": self.evicted_events,
                "evicted_tasks": self.evicted_tasks,
                "current_epoch": self._current_epoch,
                "supported_capabilities": sorted(self.supported_capabilities),
            }


def create_server(host: str, port: int, state: PeerServerState) -> ThreadingHTTPServer:
    """Create a standalone CORE-04 HTTP receiver and peer task server."""

    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def reply(self, status: int, data: dict[str, Any], *, close: bool = False) -> None:
            discard_body(self)
            encoded = json.dumps(data).encode("utf-8")
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                if close:
                    self.send_header("Connection", "close")
                    self.close_connection = True
                self.end_headers()
                self.wfile.write(encoded)
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                self.close_connection = True

        def read_json(self) -> Any:
            lengths = self.headers.get_all("Content-Length", [])
            if (
                self.headers.get("Transfer-Encoding")
                or len(lengths) != 1
                or not lengths[0].isascii()
                or not lengths[0].isdecimal()
            ):
                raise ContractError("invalid Content-Length header")
            length = int(lengths[0])
            if length <= 0:
                raise ContractError("request body must be non-empty")
            if length > state.max_body_bytes:
                raise PayloadTooLargeError(
                    f"request body exceeds {state.max_body_bytes} bytes"
                )
            body = read_body(self, length)
            if len(body) != length:
                raise ContractError("incomplete request body")
            try:
                return json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ContractError("invalid JSON request body") from exc

        def do_GET(self) -> None:
            try:
                url = urlsplit(self.path)
            except ValueError:
                self.reply(400, {"error": "invalid request path"})
                return
            if url.path == "/health":
                self.reply(
                    200,
                    {
                        "status": "ok",
                        "component": "transport-peer",
                        "schema_version": SCHEMA_VERSION,
                        **state.stats(),
                    },
                )
                return
            self.reply(404, {"error": "not found"})

        def do_POST(self) -> None:
            try:
                url = urlsplit(self.path)
            except ValueError:
                self.reply(400, {"error": "invalid request path"})
                return
            if url.path not in {"/v1/events", "/v1/tasks"}:
                self.reply(404, {"error": "not found"})
                return
            try:
                state.authorize(self.headers.get("Authorization", ""))
                payload = self.read_json()
                if url.path == "/v1/events":
                    status, ack = state.receive_event(payload)
                    self.reply(status, ack.model_dump(mode="json"))
                else:
                    status, result = state.execute_task(payload)
                    self.reply(status, result.model_dump(mode="json"))
            except AuthenticationError as exc:
                self.reply(401, {"error": str(exc)}, close=True)
            except PayloadTooLargeError as exc:
                self.reply(413, {"error": str(exc)}, close=True)
            except UnsupportedCapabilityError as exc:
                self.reply(422, {"error": str(exc)})
            except ConflictError as exc:
                self.reply(409, {"error": str(exc)})
            except (UnsupportedVersionError, ContractError) as exc:
                self.reply(400, {"error": str(exc)})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            pass

    return ThreadingHTTPServer((host, port), Handler)


def _error_from_http(status: int, message: str) -> TransportError:
    if status == 401:
        return AuthenticationError(message)
    if status == 409:
        return ConflictError(message)
    if status == 413:
        return PayloadTooLargeError(message)
    if status == 422:
        return UnsupportedCapabilityError(message)
    if status == 400:
        return ContractError(message)
    return TransportError(f"HTTP {status}: {message}")


def _extract_error_message(body: bytes) -> str:
    try:
        parsed = json.loads(body.decode("utf-8"))
        if isinstance(parsed, dict) and isinstance(parsed.get("error"), str):
            return parsed["error"]
    except (UnicodeDecodeError, json.JSONDecodeError):
        pass
    return "request rejected"


class HttpTransportClient:
    """Bounded, retrying HTTP transport adapter implementing TransportAdapter."""

    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timeout_s: float = 2.0,
        max_retries: int = 2,
        backoff_s: float = 0.05,
        max_body_bytes: int = DEFAULT_MAX_BODY_BYTES,
        max_task_payload_bytes: int = DEFAULT_MAX_TASK_PAYLOAD_BYTES,
        clock_ms: Callable[[], int] = now_ms,
        sleep: Callable[[float], None] = time.sleep,
        fault_injector: Callable[[str, int], None] | None = None,
    ) -> None:
        if not isinstance(token, str) or not token:
            raise ValueError("a nonempty bearer token is required")
        if timeout_s <= 0:
            raise ValueError("timeout_s must be positive")
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        if backoff_s < 0:
            raise ValueError("backoff_s must be non-negative")
        if max_body_bytes <= 0 or max_task_payload_bytes <= 0:
            raise ValueError("byte limits must be positive")

        self.base_url = _validate_base_url(base_url)
        self.token = token
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self.backoff_s = backoff_s
        self.max_body_bytes = max_body_bytes
        self.max_task_payload_bytes = max_task_payload_bytes
        self.clock_ms = clock_ms
        self.sleep = sleep
        self.fault_injector = fault_injector

    def send_event(self, event: Any) -> EventDelivery:
        event_id, normalized = normalize_event(event)
        body = canonical_json_bytes(normalized)
        if len(body) > self.max_body_bytes:
            raise PayloadTooLargeError(
                f"encoded event exceeds {self.max_body_bytes} bytes"
            )
        raw_reply, timing = self._post_json("send_event", "/v1/events", body)
        ack = parse_event_ack(raw_reply)
        verify_event_ack_correlation(event_id, ack)
        return EventDelivery(ack=ack, timing=timing)

    def submit_task(self, task: PeerTask) -> TaskDelivery:
        if not isinstance(task, PeerTask):
            task = parse_peer_task(task)
        decoded = task.decoded_payload_bytes()
        if decoded is not None and len(decoded) > self.max_task_payload_bytes:
            raise PayloadTooLargeError(
                f"task payload exceeds {self.max_task_payload_bytes} bytes"
            )
        if task.deadline_ms <= self.clock_ms():
            raise DeadlineExceededError("task deadline already expired")

        body = canonical_json_bytes(task.model_dump(mode="json"))
        if len(body) > self.max_body_bytes:
            raise PayloadTooLargeError(
                f"encoded task exceeds {self.max_body_bytes} bytes"
            )
        raw_reply, timing = self._post_json(
            "submit_task", "/v1/tasks", body, deadline_ms=task.deadline_ms
        )
        result = parse_task_result(raw_reply)
        verify_task_result_correlation(task, result)
        return TaskDelivery(result=result, timing=timing)

    def _post_json(
        self,
        operation: str,
        path: str,
        body: bytes,
        *,
        deadline_ms: int | None = None,
    ) -> tuple[Any, LinkTiming]:
        url = f"{self.base_url}{path}"
        total_start_ns = time.perf_counter_ns()
        last_error: TransportError | None = None

        for attempt in range(1, self.max_retries + 2):
            effective_timeout = self.timeout_s
            if deadline_ms is not None:
                remaining_s = (deadline_ms - self.clock_ms()) / 1000.0
                if remaining_s <= 0:
                    raise DeadlineExceededError("task deadline expired before retry")
                effective_timeout = min(effective_timeout, remaining_s)

            if self.fault_injector is not None:
                self.fault_injector(operation, attempt)

            request = Request(
                url,
                data=body,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.token}",
                },
            )
            attempt_start_ns = time.perf_counter_ns()
            try:
                with urlopen(request, timeout=effective_timeout) as response:
                    reply_bytes = response.read(self.max_body_bytes + 1)
                if len(reply_bytes) > self.max_body_bytes:
                    raise PayloadTooLargeError("peer response exceeds configured limit")
                rtt_ms = (time.perf_counter_ns() - attempt_start_ns) / 1_000_000.0
                total_ms = (time.perf_counter_ns() - total_start_ns) / 1_000_000.0
                try:
                    parsed = json.loads(reply_bytes.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ContractError("peer returned invalid JSON") from exc
                timing = LinkTiming(
                    operation=operation,
                    attempts=attempt,
                    request_bytes=len(body),
                    response_bytes=len(reply_bytes),
                    duration_ms=round(total_ms, 3),
                    rtt_ms=round(rtt_ms, 3),
                )
                return parsed, timing
            except HTTPError as exc:
                err_body = exc.read(self.max_body_bytes)
                message = _extract_error_message(err_body)
                if exc.code in RETRYABLE_STATUS_CODES:
                    last_error = TransportUnavailableError(f"HTTP {exc.code}: {message}")
                else:
                    raise _error_from_http(exc.code, message) from exc
            except (TimeoutError, socket.timeout) as exc:
                last_error = TransportTimeoutError(f"{operation} timed out")
                _ = exc
            except URLError as exc:
                reason = exc.reason
                if isinstance(reason, (TimeoutError, socket.timeout)):
                    last_error = TransportTimeoutError(f"{operation} timed out")
                else:
                    last_error = TransportUnavailableError(f"{operation} failed: {reason}")
            except (ConnectionError, OSError) as exc:
                last_error = TransportUnavailableError(f"{operation} connection error: {exc}")

            if attempt <= self.max_retries:
                delay = self.backoff_s * (2 ** (attempt - 1))
                if deadline_ms is not None:
                    remaining_s = (deadline_ms - self.clock_ms()) / 1000.0
                    if remaining_s <= delay:
                        raise last_error
                if delay > 0:
                    self.sleep(delay)

        assert last_error is not None
        raise last_error
