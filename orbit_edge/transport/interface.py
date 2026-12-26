"""Transport interface protocols for CORE-04."""

from __future__ import annotations

from typing import Any, Protocol

from .models import EventDelivery, PeerTask, TaskDelivery


class TransportAdapter(Protocol):
    """Common interface implemented by HTTP and optional broker adapters."""

    def send_event(self, event: Any) -> EventDelivery:
        """Deliver one versioned event envelope and return correlated ack + timing."""
        ...

    def submit_task(self, task: PeerTask) -> TaskDelivery:
        """Submit one bounded peer task and return correlated result + timing."""
        ...


class TaskExecutor(Protocol):
    """Callable peer-side task execution hook for fixture or real workers."""

    def __call__(self, task: PeerTask) -> dict[str, Any]:
        ...


class MqttPublisher(Protocol):
    """Minimal publisher hook so the optional NanoMQ adapter runs without a broker library."""

    def publish(self, topic: str, payload: bytes, qos: int = 1) -> None:
        ...
