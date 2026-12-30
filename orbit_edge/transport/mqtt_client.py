"""Real MQTT publisher for the optional NanoMQ adapter (needs paho-mqtt)."""

from __future__ import annotations

from typing import Any

from .models import TransportTimeoutError, TransportUnavailableError


def connect(host: str, port: int, *, client_id: str = "", timeout_s: float = 5.0) -> Any:
    """Open a paho client with its network loop running."""
    try:
        import paho.mqtt.client as mqtt
    except ImportError as exc:
        raise TransportUnavailableError(
            "install requirements/nanomq.txt to use a broker"
        ) from exc
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    client.connect_timeout = timeout_s
    client.max_queued_messages_set(1_000)
    try:
        client.connect(host, port, keepalive=30)
    except OSError as exc:
        raise TransportUnavailableError(f"broker connection failed: {exc}") from exc
    client.loop_start()
    return client


class PahoPublisher:
    """Waits for the broker acknowledgement, so QoS 1 success means it was accepted."""

    def __init__(self, client: Any, *, ack_timeout_s: float = 5.0) -> None:
        self._client = client
        self._ack_timeout_s = ack_timeout_s

    def publish(self, topic: str, payload: bytes, qos: int = 1) -> None:
        message = self._client.publish(topic, payload, qos=qos)
        if message.rc not in (0, 4):
            raise TransportUnavailableError(f"broker rejected publish (code {message.rc})")
        try:
            message.wait_for_publish(self._ack_timeout_s)
        except RuntimeError as exc:
            raise TransportUnavailableError("broker connection was lost") from exc
        if not message.is_published():
            raise TransportTimeoutError("broker did not acknowledge in time")
