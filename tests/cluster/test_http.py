import json
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

import pytest

from orbit_edge.cluster import ClusterRegistry
from orbit_edge.cluster.http import create_server


@pytest.fixture
def endpoint():
    registry = ClusterRegistry("join")
    with create_server("127.0.0.1", 0, registry) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def call(url, path, token, payload=None, node_token=None):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if node_token:
        headers["X-Node-Token"] = node_token
    request = Request(url + path, data=json.dumps(payload).encode() if payload is not None else None,
                      headers=headers)
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def test_http_enrollment_heartbeat_and_snapshot(endpoint):
    registration = {
        "node_id": "laptop-a",
        "endpoint": "http://127.0.0.1:8766",
        "capabilities": {"cpu_cores": 4, "memory_bytes": 8_000_000_000,
                         "providers": ["cpu"], "models": []},
        "cameras": ["camera-a"], "version": 1,
    }
    credential = "node-credential-valid"
    with pytest.raises(HTTPError) as error:
        call(endpoint, "/v1/nodes/register", "wrong", registration, credential)
    assert error.value.code == 401
    joined = call(endpoint, "/v1/nodes/register", "join", registration, credential)
    session = {"session_id": joined["session_id"]}
    heartbeat = {**session, "sequence": 0}
    assert call(endpoint, "/v1/nodes/laptop-a/heartbeat", credential, heartbeat)["status"] == "active"
    with pytest.raises(HTTPError) as error:
        call(endpoint, "/v1/nodes/laptop-a/heartbeat", credential, heartbeat)
    assert error.value.code == 409
    assert call(endpoint, "/v1/snapshot", "join")["nodes"][0]["last_sequence"] == 0
    assert len(call(endpoint, "/v1/membership/events?after=0", "join")["events"]) == 2
    assert not call(endpoint, "/v1/nodes/laptop-a/drain", credential, session)["schedulable"]
    assert call(endpoint, "/v1/nodes/laptop-a/remove", credential, session)["status"] == "removed"
    assert call(endpoint, "/v1/snapshot", "join")["nodes"] == []


def test_http_size_cursor_and_opaque_identity(endpoint):
    registration = {
        "node_id": "opaque?node%20",
        "endpoint": "http://localhost:8766",
        "capabilities": {"cpu_cores": 2, "memory_bytes": 4_000_000_000,
                         "providers": ["cpu"], "models": []},
        "cameras": [], "version": 1,
    }
    credential = "node-credential-http-test"
    with pytest.raises(HTTPError) as error:
        call(endpoint, "/v1/nodes/register", "join", {**registration, "padding": "x" * 33_000}, credential)
    assert error.value.code == 413
    assert call(endpoint, "/v1/snapshot", "join")["nodes"] == []
    joined = call(endpoint, "/v1/nodes/register", "join", registration, credential)
    node_path = quote(registration["node_id"], safe="")
    result = call(endpoint, f"/v1/nodes/{node_path}/heartbeat", credential,
                  {"session_id": joined["session_id"], "sequence": 0})
    assert result["node_id"] == registration["node_id"]
    with pytest.raises(HTTPError) as error:
        call(endpoint, "/v1/membership/events?after=", "join")
    assert error.value.code == 400
