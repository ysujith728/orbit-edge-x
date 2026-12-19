from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest
from pydantic import ValidationError

from orbit_edge.cluster import ClusterRegistry, Heartbeat, NodeRegistration
from orbit_edge.cluster.identity import load_or_create_identity
from orbit_edge.cluster.models import SessionRequest
from orbit_edge.cluster.registry import AuthenticationError, CapacityError, ConflictError, EventGapError


JOIN = "cluster-test-join"


class Clock:
    def __init__(self):
        self.now = 0.0

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture
def cluster():
    timer = Clock()
    registry = ClusterRegistry(JOIN, clock=lambda: timer.now, wall_clock_ms=lambda: int(timer.now * 1000))
    return registry, timer


def registration(number, **overrides):
    values = {
        "node_id": f"worker-{number}",
        "endpoint": f"http://127.0.0.1:{8800 + number}",
        "capabilities": {
            "cpu_cores": 4, "memory_bytes": 8_000_000_000,
            "providers": ["cpu"], "models": ["fixture-model"],
        },
        "cameras": [f"camera-{number}"],
        "version": 1,
    }
    return NodeRegistration.model_validate({**values, **overrides})


def token(number):
    return f"node-credential-{number}-test"


def enroll(registry, number, **overrides):
    return registry.register(registration(number, **overrides), join_token=JOIN, node_token=token(number))


def beat(registry, number, session, sequence, **kwargs):
    return registry.heartbeat(
        f"worker-{number}", Heartbeat(session_id=session, sequence=sequence),
        node_token=kwargs.get("node_token", token(number)),
    )


def test_three_independent_nodes_snapshot_and_ordered_events(cluster):
    registry, _ = cluster
    for number in (3, 1, 2):
        enroll(registry, number)
    snapshot = registry.snapshot()
    assert [node["node_id"] for node in snapshot["nodes"]] == ["worker-1", "worker-2", "worker-3"]
    assert all(node["schedulable"] for node in snapshot["nodes"])
    assert {camera["camera_id"] for camera in snapshot["cameras"]} == {"camera-1", "camera-2", "camera-3"}
    assert [event["sequence"] for event in registry.events_since(0)["events"]] == [1, 2, 3]
    assert snapshot["sequence"] == 3
    assert all("session_id" not in node and "node_token" not in node for node in snapshot["nodes"])


def test_invalid_enrollment_and_conflicting_identity(cluster):
    registry, _ = cluster
    with pytest.raises(AuthenticationError):
        registry.register(registration(1), join_token="wrong", node_token=token(1))
    assert registry.snapshot()["nodes"] == []
    enroll(registry, 1)
    with pytest.raises(ConflictError):
        registry.register(registration(1), join_token=JOIN, node_token=token(2))
    with pytest.raises(ConflictError):
        enroll(registry, 2, cameras=["camera-1"])
    with pytest.raises(ConflictError):
        enroll(registry, 2, endpoint="http://127.0.0.1:8801")
    assert registry.snapshot()["sequence"] == 1


def test_timeout_rejoin_fences_old_session_and_sequences(cluster):
    registry, timer = cluster
    joined = enroll(registry, 1)
    old = joined["session_id"]
    assert beat(registry, 1, old, 0)["last_sequence"] == 0
    timer.advance(2)
    assert registry.snapshot()["nodes"][0]["status"] == "suspected"
    with pytest.raises(ConflictError):
        beat(registry, 1, old, 0)
    assert registry.snapshot()["nodes"][0]["last_seen_ms"] == 0
    timer.advance(3.999)
    assert registry.snapshot()["nodes"][0]["status"] == "suspected"
    timer.advance(0.001)
    assert registry.snapshot()["nodes"][0]["status"] == "offline"
    with pytest.raises(ConflictError):
        beat(registry, 1, old, 1)
    new = enroll(registry, 1, endpoint="http://127.0.0.1:9901")["session_id"]
    assert UUID(new) != UUID(old)
    with pytest.raises(ConflictError):
        beat(registry, 1, old, 99)
    with pytest.raises(AuthenticationError):
        beat(registry, 1, new, 0, node_token="wrong")
    assert beat(registry, 1, new, 0)["status"] == "active"
    assert registry.snapshot()["nodes"][0]["endpoint"] == "http://127.0.0.1:9901"


def test_suspected_can_recover_from_fresh_heartbeat(cluster):
    registry, timer = cluster
    session = enroll(registry, 1)["session_id"]
    timer.advance(3)
    assert registry.snapshot()["nodes"][0]["status"] == "suspected"
    assert beat(registry, 1, session, 1)["status"] == "active"


def test_drain_then_remove_and_later_explicit_rejoin(cluster):
    registry, _ = cluster
    session = enroll(registry, 1)["session_id"]
    request = SessionRequest(session_id=session)
    with pytest.raises(ConflictError):
        registry.remove("worker-1", request, node_token=token(1))
    draining = registry.drain("worker-1", request, node_token=token(1))
    assert draining["status"] == "draining"
    assert not draining["schedulable"]
    assert beat(registry, 1, session, 1)["status"] == "draining"
    fresh = enroll(registry, 1)["session_id"]
    assert registry.snapshot()["nodes"][0]["status"] == "draining"
    removed = registry.remove("worker-1", SessionRequest(session_id=fresh), node_token=token(1))
    assert removed["status"] == "removed"
    assert registry.snapshot()["nodes"] == []
    assert registry.snapshot()["cameras"] == []
    with pytest.raises(ConflictError):
        beat(registry, 1, fresh, 2)
    assert enroll(registry, 1)["node"]["status"] == "active"


def test_removed_members_release_capacity_and_retained_credentials_remain_fenced():
    registry = ClusterRegistry(JOIN, node_limit=1, retired_limit=1)
    first = enroll(registry, 1)["session_id"]
    with pytest.raises(CapacityError):
        enroll(registry, 2)
    request = SessionRequest(session_id=first)
    registry.drain("worker-1", request, node_token=token(1))
    registry.remove("worker-1", request, node_token=token(1))
    removed_sequence = registry.snapshot()["sequence"]
    assert registry.remove("worker-1", request, node_token=token(1))["status"] == "removed"
    assert registry.snapshot()["sequence"] == removed_sequence
    with pytest.raises(ConflictError):
        registry.register(registration(1), join_token=JOIN, node_token=token(2))
    second = enroll(registry, 2)["session_id"]
    with pytest.raises(CapacityError):
        enroll(registry, 1)
    request = SessionRequest(session_id=second)
    registry.drain("worker-2", request, node_token=token(2))
    registry.remove("worker-2", request, node_token=token(2))
    # Oldest retired entry is evicted; its expired session still cannot act.
    with pytest.raises(AuthenticationError):
        beat(registry, 1, first, 0)
    assert enroll(registry, 3)["node"]["status"] == "active"
    assert len(registry.snapshot()["nodes"]) == 1


def test_normalized_origins_and_offline_drain(cluster):
    registry, timer = cluster
    first = enroll(registry, 1, endpoint="HTTP://LOCALHOST:80/")
    assert first["node"]["endpoint"] == "http://localhost"
    with pytest.raises(ConflictError):
        enroll(registry, 2, endpoint="http://localhost/")
    timer.advance(6)
    result = registry.drain("worker-1", SessionRequest(session_id=first["session_id"]), node_token=token(1))
    assert result["status"] == "offline"
    assert result["drain_requested"]
    assert not result["schedulable"]
    assert enroll(registry, 2, endpoint="http://localhost/")["node"]["status"] == "active"


@pytest.mark.parametrize("overrides", [
    {"version": 2}, {"version": True}, {"endpoint": "ftp://localhost"},
    {"endpoint": "http://user:pass@localhost"}, {"cameras": ["camera", "camera"]},
    {"endpoint": " http://localhost"}, {"endpoint": "http://localhost?"},
    {"node_id": "bad/id"},
])
def test_invalid_contract(overrides):
    with pytest.raises(ValidationError):
        registration(1, **overrides)


def test_unknown_sensor_values_and_additive_fields():
    original = registration(1).model_dump(mode="json")
    original["capabilities"]["cpu_cores"] = None
    original["future_field"] = {"sample": 42}
    assert NodeRegistration.model_validate(original).capabilities.cpu_cores is None


def test_event_gap_and_returned_history_is_detached():
    registry = ClusterRegistry(JOIN, event_limit=2)
    for number in range(1, 4):
        enroll(registry, number)
    with pytest.raises(EventGapError):
        registry.events_since(0)
    events = registry.events_since(1)
    events["events"][0]["node"]["status"] = "corrupt"
    assert registry.events_since(1)["events"][0]["node"]["status"] == "active"


def test_concurrent_identity_initialization_and_restart(tmp_path):
    path = tmp_path / "identity.sqlite3"
    with ThreadPoolExecutor(max_workers=4) as pool:
        identities = list(pool.map(lambda _: load_or_create_identity(path), range(8)))
    assert all(identity == identities[0] for identity in identities)
    assert load_or_create_identity(path) == identities[0]
    assert load_or_create_identity(tmp_path / "another.sqlite3") != identities[0]


def test_concurrent_conflicting_registration_has_one_winner():
    registry = ClusterRegistry(JOIN)

    def attempt(number):
        try:
            return registry.register(registration(1), join_token=JOIN, node_token=token(number))
        except ConflictError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, [1, 2]))
    assert sum(result is not None for result in results) == 1
    assert len(registry.snapshot()["nodes"]) == 1
