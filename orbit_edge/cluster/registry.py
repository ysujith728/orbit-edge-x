"""Thread-safe membership state machine; clocks and inputs are injectable."""

from collections import OrderedDict, deque
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import hmac
from threading import RLock
import time
from uuid import UUID, uuid4

from .models import Heartbeat, NodeRegistration, NodeStatus, SessionRequest


class RegistryError(Exception):
    """Base exception for rejected membership operations."""


class AuthenticationError(RegistryError):
    pass


class ConflictError(RegistryError):
    pass


class CapacityError(RegistryError):
    pass


class EventGapError(RegistryError):
    pass


def _digest(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


@dataclass
class _Node:
    registration: NodeRegistration
    credential_digest: bytes
    session_id: UUID
    status: NodeStatus
    last_seen: float
    last_seen_ms: int
    last_sequence: int | None = None
    drain_requested: bool = False

    def view(self) -> dict:
        return {
            **self.registration.model_dump(mode="json"),
            "status": self.status.value,
            "schedulable": self.status is NodeStatus.ACTIVE,
            "last_seen_ms": self.last_seen_ms,
            "last_sequence": self.last_sequence,
            "drain_requested": self.drain_requested,
        }


class ClusterRegistry:
    def __init__(
        self,
        join_token: str,
        *,
        heartbeat_interval: float = 2.0,
        missed_heartbeat_limit: int = 3,
        event_limit: int = 1024,
        node_limit: int = 1024,
        retired_limit: int = 1024,
        clock: Callable[[], float] = time.monotonic,
        wall_clock_ms: Callable[[], int] = lambda: time.time_ns() // 1_000_000,
    ):
        if not join_token:
            raise ValueError("join token is required")
        if not (0 < heartbeat_interval < float("inf")) or missed_heartbeat_limit < 2:
            raise ValueError("heartbeat interval must be positive; limit at least two")
        if event_limit < 1 or node_limit < 1 or retired_limit < 1:
            raise ValueError("event, node and retired identity limits must be positive")
        self._join_digest = _digest(join_token)
        self.heartbeat_interval = heartbeat_interval
        self.offline_after = heartbeat_interval * missed_heartbeat_limit
        self._clock = clock
        self._wall_clock_ms = wall_clock_ms
        self._node_limit = node_limit
        self._retired_limit = retired_limit
        self._nodes: dict[str, _Node] = {}
        self._retired: OrderedDict[str, None] = OrderedDict()
        self._events: deque[dict] = deque(maxlen=event_limit)
        self._event_sequence = 0
        self._lock = RLock()

    def authorize_join(self, token: str) -> None:
        if not hmac.compare_digest(self._join_digest, _digest(token)):
            raise AuthenticationError("invalid enrollment credential")

    def _emit(self, node: _Node, kind: str, previous: NodeStatus | None = None) -> None:
        self._event_sequence += 1
        event = {
            "sequence": self._event_sequence,
            "kind": kind,
            "timestamp_ms": self._wall_clock_ms(),
            "previous_status": previous.value if previous else None,
            "node": node.view(),
        }
        self._events.append(event)

    def _transition(self, node: _Node, status: NodeStatus, kind: str) -> None:
        old = node.status
        if old is not status:
            node.status = status
            self._emit(node, kind, old)

    def _refresh(self, now: float) -> None:
        for node in self._nodes.values():
            if node.status is NodeStatus.REMOVED:
                continue
            age = now - node.last_seen
            if age >= self.offline_after:
                self._transition(node, NodeStatus.OFFLINE, "heartbeat_timeout")
            elif age >= self.heartbeat_interval and node.status is NodeStatus.ACTIVE:
                self._transition(node, NodeStatus.SUSPECTED, "heartbeat_missed")

    def _authenticate(
        self, node_id: str, token: str, session_id: UUID, *, allow_removed: bool = False
    ) -> _Node:
        node = self._nodes.get(node_id)
        if node is None or not hmac.compare_digest(node.credential_digest, _digest(token)):
            raise AuthenticationError("invalid node credential")
        if node.session_id != session_id or (node.status is NodeStatus.REMOVED and not allow_removed):
            raise ConflictError("session is stale; register again")
        return node

    def verify_session(self, node_id: str, session_id: UUID, *, node_token: str) -> None:
        """Authenticate a worker message that is not itself a heartbeat."""
        with self._lock:
            self._refresh(self._clock())
            node = self._authenticate(node_id, node_token, session_id)
            if node.status is NodeStatus.OFFLINE:
                raise ConflictError("node is offline; register again")

    def _check_inventory(self, registration: NodeRegistration) -> None:
        for other_id, other in self._nodes.items():
            if other_id == registration.node_id or other.status is NodeStatus.REMOVED:
                continue
            if set(registration.cameras).intersection(other.registration.cameras):
                raise ConflictError("camera ID already belongs to another node")
            if (
                other.status is not NodeStatus.OFFLINE
                and other.registration.endpoint == registration.endpoint
            ):
                raise ConflictError("endpoint already registered to another node")

    def register(
        self, registration: NodeRegistration, *, join_token: str, node_token: str
    ) -> dict:
        self.authorize_join(join_token)
        if len(node_token) < 16 or len(node_token) > 256:
            raise AuthenticationError("invalid node credential")
        credential = _digest(node_token)
        with self._lock:
            now = self._clock()
            old = self._nodes.get(registration.node_id)
            if old is not None and not hmac.compare_digest(old.credential_digest, credential):
                raise ConflictError("node ID belongs to another credential")
            self._refresh(now)
            self._check_inventory(registration)
            new_slot = old is None or old.status is NodeStatus.REMOVED
            if new_slot and len(self._nodes) - len(self._retired) >= self._node_limit:
                raise CapacityError("registry node limit reached")
            draining = old is not None and old.drain_requested and old.status is not NodeStatus.REMOVED
            node = _Node(
                registration=registration,
                credential_digest=credential,
                session_id=uuid4(),
                status=NodeStatus.DRAINING if draining else NodeStatus.ACTIVE,
                last_seen=now,
                last_seen_ms=self._wall_clock_ms(),
                drain_requested=draining,
            )
            self._nodes[registration.node_id] = node
            self._retired.pop(registration.node_id, None)
            self._emit(node, "registered" if old is None else "rejoined", old.status if old else None)
            return {
                "session_id": str(node.session_id),
                "heartbeat_interval_seconds": self.heartbeat_interval,
                "node": node.view(),
            }

    def heartbeat(self, node_id: str, heartbeat: Heartbeat, *, node_token: str) -> dict:
        with self._lock:
            node = self._authenticate(node_id, node_token, heartbeat.session_id)
            now = self._clock()
            self._refresh(now)
            if node.last_sequence is not None and heartbeat.sequence <= node.last_sequence:
                raise ConflictError("heartbeat sequence is stale")
            previous = node.status
            if previous is NodeStatus.OFFLINE:
                raise ConflictError("node is offline; register again")
            node.last_sequence = heartbeat.sequence
            node.last_seen = now
            node.last_seen_ms = self._wall_clock_ms()
            node.status = NodeStatus.DRAINING if node.drain_requested else NodeStatus.ACTIVE
            self._emit(node, "heartbeat", previous)
            return node.view()

    def drain(self, node_id: str, request: SessionRequest, *, node_token: str) -> dict:
        with self._lock:
            node = self._authenticate(node_id, node_token, request.session_id)
            self._refresh(self._clock())
            if not node.drain_requested:
                node.drain_requested = True
                previous = node.status
                if node.status is not NodeStatus.OFFLINE:
                    node.status = NodeStatus.DRAINING
                self._emit(node, "drain_requested", previous)
            return node.view()

    def remove(self, node_id: str, request: SessionRequest, *, node_token: str) -> dict:
        with self._lock:
            node = self._authenticate(node_id, node_token, request.session_id, allow_removed=True)
            if node.status is NodeStatus.REMOVED:
                return node.view()
            if not node.drain_requested:
                raise ConflictError("node must drain before removal")
            self._transition(node, NodeStatus.REMOVED, "removed")
            self._retired[node_id] = None
            if len(self._retired) > self._retired_limit:
                oldest, _ = self._retired.popitem(last=False)
                del self._nodes[oldest]
            return node.view()

    def snapshot(self) -> dict:
        with self._lock:
            self._refresh(self._clock())
            nodes = [node.view() for _, node in sorted(self._nodes.items()) if node.status is not NodeStatus.REMOVED]
            cameras = [
                {"camera_id": camera, "node_id": node["node_id"], "status": node["status"]}
                for node in nodes
                for camera in sorted(node["cameras"])
            ]
            return {"sequence": self._event_sequence, "nodes": nodes, "cameras": cameras}

    def events_since(self, sequence: int) -> dict:
        with self._lock:
            self._refresh(self._clock())
            oldest = self._events[0]["sequence"] if self._events else self._event_sequence + 1
            if sequence < oldest - 1 or sequence > self._event_sequence:
                raise EventGapError("snapshot required before consuming events")
            return {
                "sequence": self._event_sequence,
                "events": [deepcopy(event) for event in self._events if event["sequence"] > sequence],
            }
