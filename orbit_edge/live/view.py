"""Head state for the live map: links, expected arrivals, alerts, search and what-if."""

from collections import OrderedDict
from uuid import uuid4

from orbit_edge.arrival import Arrival, ArrivalMonitor, ArrivalStatus
from orbit_edge.cluster.registry import ClusterRegistry
from orbit_edge.handover.models import Topology, TrackEvent
from orbit_edge.handover.predictor import HandoverPredictor
from orbit_edge.integration.scheduling_view import SchedulingView
from orbit_edge.search import SearchResult, ask, parse_phrase
from orbit_edge.search.federated import Fetch
from orbit_edge.whatif import CameraSource, WhatIfReport, what_if

from .messages import StreamReport, StreamUpdate

STREAM_FRESH_MS = 6_000
MAX_ALERTS = 100
MAX_EVENT_IDS = 20_000
HEAD_ID = "head"

ALERT_TEXT = {
    ArrivalStatus.MISSING: ("Expected arrival missed", "Please check the area between them."),
    ArrivalStatus.ARRIVED_LATE: ("Late arrival, resolved", "Seen after the expected time."),
    ArrivalStatus.UNVERIFIABLE: (
        "Arrival could not be checked", "The next camera was unavailable during the wait.",
    ),
}


class OwnershipError(ValueError):
    """A laptop reported a camera that belongs to another laptop."""


class LiveView(SchedulingView):
    def __init__(
        self,
        registry: ClusterRegistry,
        topology: Topology,
        *,
        clock_ms,
        arrivals: ArrivalMonitor | None = None,
    ) -> None:
        super().__init__(registry)
        self._clock_ms = clock_ms
        self._topology = topology
        self._predictor = HandoverPredictor(topology, clock_ms=clock_ms)
        self._arrivals = arrivals or ArrivalMonitor()
        self._streams: dict[str, tuple[str, int, StreamReport]] = {}
        self._outbox: dict[str, int | None] = {}
        self._links: list[dict] = []
        self._alerts: OrderedDict[str, dict] = OrderedDict()
        self._event_ids: OrderedDict[str, None] = OrderedDict()
        self.arrival_counts = dict.fromkeys(ArrivalStatus, 0)

    # Worker input -----------------------------------------------------------

    def _own(self, node_id: str, camera_id: str) -> None:
        camera = self._cameras.get(camera_id)
        if camera is None or camera["node_id"] != node_id:
            raise OwnershipError("camera is not registered to this laptop")

    def update_streams(self, update: StreamUpdate, now_ms: int) -> None:
        with self._lock:
            self._refresh(now_ms)
            for stream in update.streams:
                self._own(update.node_id, stream.camera_id)
            for stream in update.streams:
                self._streams[stream.camera_id] = (update.node_id, now_ms, stream)
            self._outbox[update.node_id] = update.outbox_pending
            self._refresh(now_ms)

    def ingest_track(self, event: TrackEvent, now_ms: int) -> bool:
        """Return False for a duplicate delivery. Late replays still count."""
        with self._lock:
            self._refresh(now_ms)
            self._own(event.node_id, event.camera_id)
            key = str(event.event_id)
            if key in self._event_ids:
                return False
            self._event_ids[key] = None
            if len(self._event_ids) > MAX_EVENT_IDS:
                self._event_ids.popitem(last=False)
            for arrival in self._arrivals.observe(event):
                self._resolve(arrival, now_ms)
            prediction = self._predictor.consume(event)
            if prediction.status == "hint" and prediction.hint:
                self._arrivals.expect(prediction.hint, event)
            self._refresh(now_ms)
            return True

    # Derived state ----------------------------------------------------------

    def _camera_live(self, camera_id: str, now_ms: int) -> bool:
        entry = self._streams.get(camera_id)
        if entry is None:
            return False
        node_id, at_ms, stream = entry
        node = self._nodes.get(node_id)
        return (
            stream.status == "live"
            and 0 <= now_ms - at_ms <= STREAM_FRESH_MS
            and node is not None
            and node["status"] in {"active", "suspected", "draining"}
        )

    def _resolve(self, arrival: Arrival, now_ms: int) -> None:
        if arrival.status is ArrivalStatus.PENDING:
            return
        self.arrival_counts[arrival.status] += 1
        if arrival.status not in ALERT_TEXT:
            return
        title, advice = ALERT_TEXT[arrival.status]
        returned = " They may have turned back." if arrival.may_have_returned else ""
        alert = {
            "id": str(arrival.arrival_id),
            "status": arrival.status.value,
            "timestamp_ms": now_ms,
            "title": title,
            "detail": f"A {arrival.label} left {arrival.source_camera_id} and was expected "
            f"at {arrival.target_camera_id}. {advice}{returned}",
            "source_camera_id": arrival.source_camera_id,
            "target_camera_id": arrival.target_camera_id,
            "synthetic": arrival.synthetic,
        }
        self._alerts[alert["id"]] = alert
        self._alerts.move_to_end(alert["id"])
        if len(self._alerts) > MAX_ALERTS:
            self._alerts.popitem(last=False)
        self._emit(now_ms, "alert", alert=alert)

    def _note_membership(self, before: dict[str, str], now_ms: int) -> None:
        for node_id, node in self._nodes.items():
            was, status = before.get(node_id), node["status"]
            if was is None:
                kind, title = "membership", "Laptop joined"
            elif status == "offline" and was != "offline":
                kind, title = "membership", "Laptop went offline"
            elif was == "offline" and status == "active":
                kind, title = "recovery", "Laptop reconnected"
            else:
                continue
            activity = {
                "id": str(uuid4()), "kind": kind, "timestamp_ms": now_ms, "title": title,
                "detail": f"{node_id} with camera(s): {', '.join(node['cameras']) or 'none'}.",
                "node_id": node_id,
            }
            self._activity.append(activity)
            self._emit(now_ms, "activity", activity=activity)

    def _refresh(self, now_ms: int) -> None:
        before = {node_id: node["status"] for node_id, node in self._nodes.items()}
        super()._refresh(now_ms)
        self._note_membership(before, now_ms)
        for arrival in self._arrivals.tick(
            now_ms, lambda camera: self._camera_live(camera, now_ms)
        ):
            self._resolve(arrival, now_ms)
        links = self._build_links(now_ms)
        if links != self._links:
            self._links = links
            self._emit(now_ms, "links", links=links)

    def _build_links(self, now_ms: int) -> list[dict]:
        links = []
        for camera_id, camera in sorted(self._cameras.items()):
            entry = self._streams.get(camera_id)
            stream = entry[2] if entry and entry[0] == camera["node_id"] else None
            live = self._camera_live(camera_id, now_ms)
            waiting = stream is not None and stream.status in {"connecting", "reconnecting"}
            node_up = self._nodes[camera["node_id"]]["status"] != "offline"
            links.append({
                "id": f"stream:{camera_id}",
                "kind": "stream",
                "source": camera_id,
                "target": camera["node_id"],
                "status": "live" if live else "waiting" if waiting and node_up else "down",
                "fps": round(stream.fps, 1) if live and stream.fps is not None else None,
                "rtt_ms": None,
                "expected_at_ms": None,
            })
        for node_id, node in sorted(self._nodes.items()):
            history = self._samples.get(node_id)
            up = node["status"] in {"active", "draining"}
            rtt = history[-1].rtt_ms if up and history else None
            links.append({
                "id": f"control:{node_id}",
                "kind": "control",
                "source": node_id,
                "target": HEAD_ID,
                "status": "live" if up else "waiting" if node["status"] == "suspected" else "down",
                "fps": None,
                "rtt_ms": round(rtt, 1) if rtt is not None else None,
                "expected_at_ms": None,
            })
        for arrival in self._arrivals.pending():
            links.append({
                "id": f"predicted:{arrival.arrival_id}",
                "kind": "predicted",
                "source": arrival.source_camera_id,
                "target": arrival.target_camera_id,
                "status": "waiting",
                "fps": None,
                "rtt_ms": None,
                "expected_at_ms": arrival.expected_at_ms,
            })
        return links

    def snapshot(self, now_ms: int) -> dict:
        with self._lock:
            return super().snapshot(now_ms) | {
                "head": {"node_id": HEAD_ID, "mode": "fixed"},
                "links": list(self._links),
                "alerts": list(self._alerts.values()),
            }

    # Operator questions -----------------------------------------------------

    def schedule(self, task, now_ms, *, leader_epoch, assignment_epoch, hint=None):
        with self._lock:
            hints = self._predictor.active_hints(now_ms)
            soonest = min(hints, key=lambda item: item.estimated_arrival_ms, default=None)
            return super().schedule(
                task,
                now_ms,
                leader_epoch=leader_epoch,
                assignment_epoch=assignment_epoch,
                hint=hint or soonest,
            )

    def ask(self, text: str, now_ms: int, fetch: Fetch) -> tuple[SearchResult, tuple[str, ...]]:
        """The lock is released before the network calls start."""
        parsed = parse_phrase(text, now_ms)
        with self._lock:
            self._refresh(now_ms)
            nodes = {
                node_id: node["endpoint"] if node["status"] != "offline" else None
                for node_id, node in self._nodes.items()
            }
        return ask(parsed.query, nodes, fetch), parsed.ignored

    def rehearse_failure(self, node_id: str, now_ms: int) -> WhatIfReport:
        with self._lock:
            self._refresh(now_ms)
            if node_id not in self._nodes:
                raise ValueError("unknown node")
            workers, _ = self._workers()
            cameras = [
                CameraSource(
                    camera_id=camera_id,
                    node_id=camera["node_id"],
                    portable=camera_id in self._streams
                    and self._streams[camera_id][2].portable,
                )
                for camera_id, camera in self._cameras.items()
            ]
            capabilities = self._nodes[node_id]["capabilities"]
        return what_if(
            node_id,
            workers,
            cameras,
            now_ms,
            model=(capabilities["models"] or ["unknown"])[0],
            provider=(capabilities["providers"] or ["cpu"])[0],
        )
