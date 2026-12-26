"""Unit tests for CORE-04 transport models, envelopes, and NanoMQ adapter."""

import json
import pytest

from orbit_edge.transport import (
    DEFAULT_MAX_TASK_PAYLOAD_BYTES,
    ContractError,
    CorrelationMismatchError,
    EventAck,
    NanoMqMetadataAdapter,
    PayloadTooLargeError,
    TaskResult,
    TaskStatus,
    TransportUnavailableError,
    UnsupportedVersionError,
    build_topic,
    encode_payload_bytes,
    normalize_event,
    parse_peer_task,
)
from orbit_edge.transport.fixtures import (
    FIXTURE_TASK_ID,
    FakeMqttPublisher,
    peer_task_fixture,
    starter_detection_event,
    v1_detection_event_dict,
)
from orbit_edge.transport.models import (
    verify_event_ack_correlation,
    verify_task_result_correlation,
)
from shared.detection import Detection, DetectionEvent as SharedDetectionEvent


def test_normalize_starter_and_shared_detection_events():
    starter = starter_detection_event()
    starter_id, starter_payload = normalize_event(starter)
    assert starter_id == starter.event_id
    assert starter_payload["bright_pixels"] == 42
    assert starter_payload["schema_version"] == 1

    shared = SharedDetectionEvent(
        event_id="99999999-9999-4999-8999-999999999999",
        node_id="worker-b",
        camera_id="camera-b",
        frame_seq=3,
        captured_at_ms=1_735_000_000_123,
        detections=(
            Detection(label="car", bbox_xyxy=(1.0, 2.0, 50.0, 40.0), confidence=0.85, class_id=2),
        ),
        synthetic=True,
    )
    shared_id, shared_payload = normalize_event(shared)
    assert shared_id == str(shared.event_id)
    assert shared_payload["detections"][0]["label"] == "car"

    additive = v1_detection_event_dict(extra_field="keep-me")
    _, additive_payload = normalize_event(additive)
    assert additive_payload["future_metadata"] == "keep-me"


def test_normalize_event_accepts_version_field_and_rejects_bad_events():
    ev_id, payload = normalize_event(
        {"event_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "version": 1, "node_id": "n1"}
    )
    assert ev_id == "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    assert payload["version"] == 1

    with pytest.raises(UnsupportedVersionError):
        normalize_event({"event_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"})

    with pytest.raises(UnsupportedVersionError):
        normalize_event({"event_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "schema_version": 2})

    with pytest.raises(ContractError):
        normalize_event({"event_id": "not-a-uuid", "schema_version": 1})

    with pytest.raises(ContractError):
        normalize_event({"event_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "schema_version": 1, "x": float("nan")})


def test_peer_task_validation_and_payload_limit():
    raw = peer_task_fixture(payload_bytes=b"hello").model_dump(mode="json")
    raw["additive_future_field"] = 123
    parsed = parse_peer_task(raw)
    assert parsed.decoded_payload_bytes() == b"hello"

    with pytest.raises(UnsupportedVersionError):
        parse_peer_task({**raw, "schema_version": 99})

    with pytest.raises(ContractError):
        parse_peer_task({**raw, "payload_ref": None, "payload_b64": None})

    with pytest.raises(PayloadTooLargeError):
        encode_payload_bytes(b"x" * (DEFAULT_MAX_TASK_PAYLOAD_BYTES + 1))


def test_correlation_checks_catch_mismatches():
    task = peer_task_fixture(task_id=FIXTURE_TASK_ID, attempt=2, assignment_epoch=3)
    bad_result = TaskResult(
        task_id=FIXTURE_TASK_ID,
        attempt=1,
        assignment_epoch=3,
        status=TaskStatus.SUCCEEDED,
        result={},
        execution_ms=1.0,
    )
    with pytest.raises(CorrelationMismatchError):
        verify_task_result_correlation(task, bad_result)

    bad_ack = EventAck(
        event_id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
        accepted=True,
        duplicate=False,
    )
    with pytest.raises(CorrelationMismatchError):
        verify_event_ack_correlation("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", bad_ack)


def test_nanomq_adapter_requires_publisher_and_publishes_qos1():
    unconfigured = NanoMqMetadataAdapter(publisher=None)
    with pytest.raises(TransportUnavailableError):
        unconfigured.publish_metadata(v1_detection_event_dict())

    stub = FakeMqttPublisher()
    adapter = NanoMqMetadataAdapter(stub, qos=1, simulated_broker=True)
    record = adapter.publish_metadata(v1_detection_event_dict(), channel="tracks")
    assert record.topic == "orbit/v1/nodes/worker-a/tracks"
    assert record.qos == 1
    assert record.simulated_broker is True
    assert len(stub.published) == 1
    topic, payload, qos = stub.published[0]
    assert topic == record.topic
    assert qos == 1
    assert json.loads(payload.decode("utf-8"))["future_metadata"] == "additive-ok"

    assert build_topic("worker-a", legacy=True) == "orbit/nodes/worker-a/telemetry"
    with pytest.raises(ContractError):
        build_topic("worker/bad+#")

    with pytest.raises(TransportUnavailableError):
        adapter.submit_task(peer_task_fixture())
