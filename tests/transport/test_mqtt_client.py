import pytest

from orbit_edge.transport.fixtures import v1_detection_event_dict
from orbit_edge.transport.models import TransportTimeoutError, TransportUnavailableError
from orbit_edge.transport.mqtt_client import PahoPublisher
from orbit_edge.transport.nanomq import NanoMqMetadataAdapter


class Message:
    def __init__(self, rc=0, published=True, lost=False):
        self.rc, self.published, self.lost = rc, published, lost

    def wait_for_publish(self, timeout):
        if self.lost:
            raise RuntimeError("not connected")

    def is_published(self):
        return self.published


class Client:
    def __init__(self, message):
        self.message, self.calls = message, []

    def publish(self, topic, payload, qos):
        self.calls.append((topic, qos))
        return self.message


def send(message):
    client = Client(message)
    NanoMqMetadataAdapter(PahoPublisher(client)).publish_metadata(
        v1_detection_event_dict(), channel="tracks"
    )
    return client


def test_acknowledged_publish_uses_qos_1_and_track_topic():
    ((topic, qos),) = send(Message()).calls
    assert topic.startswith("orbit/v1/nodes/") and topic.endswith("/tracks")
    assert qos == 1


@pytest.mark.parametrize(
    ("message", "error"),
    [
        (Message(rc=7), TransportUnavailableError),
        (Message(lost=True), TransportUnavailableError),
        (Message(published=False), TransportTimeoutError),
    ],
)
def test_unacknowledged_publish_is_never_success(message, error):
    with pytest.raises(error):
        send(message)
