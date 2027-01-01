"""Head state for the live map: links, expected arrivals, alerts, search and what-if."""

from collections import OrderedDict, deque
from uuid import uuid4

from orbit_edge.arrival import Arrival, ArrivalMonitor, ArrivalStatus
from orbit_edge.cluster.registry import ClusterRegistry
from orbit_edge.handover.models import Topology, TrackEvent
from orbit_edge.handover.predictor import HandoverPredictor
from orbit_edge.incidents import IncidentStore, Review
from orbit_edge.integration.scheduling_view import SchedulingView
from orbit_edge.scheduler.models import Reading
from orbit_edge.scheduler.placement import forecast_cpu
from orbit_edge.search import SearchResult, ask, parse_phrase
from orbit_edge.search.federated import Fetch
from orbit_edge.whatif import CameraSource, WhatIfReport, what_if

from .messages import StreamReport, StreamUpdate
from .report import machine, spread
from .site import Site, site_view

STREAM_FRESH_MS = 6_000
MAX_ALERTS = 100
MAX_EVENT_IDS = 20_000
HEAD_ID = "head"
HISTORY = 1_800  # One hour of two-second samples per laptop.
LIVE_DELIVERY_MS = 5_000  # Older records waited in an outbox.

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
        incidents: IncidentStore | None = None,
        site: Site | None = None,
    ) -> None:
        super().__init__(registry)
        self._clock_ms = clock_ms
        self._topology = topology
        self._predictor = HandoverPredictor(topology, clock_ms=clock_ms)
        self._arrivals = arrivals or ArrivalMonitor()
        self._streams: dict[str, tuple[str, int, StreamReport]] = {}
        self._outbox: dict[str, int | None] = {}
        self._links: list[dict] = []
        self._site = site or Site()
        self._incidents = incidents or IncidentStore()
        self._alerts: OrderedDict[str, dict] = OrderedDict(
            (alert["id"], alert) for alert in reversed(self._incidents.recent(MAX_ALERTS))
        )
        self._cameras_health: list[dict] = []
        self._started_ms = clock_ms()
        self._history: dict[str, deque[dict]] = {}
        self._offline_count: dict[str, int] = {}
        self._delays: deque[int] = deque(maxlen=20_000)
        self._wake_served: OrderedDict[str, int] = OrderedDict()
        self._wake_leads: deque[int] = deque(maxlen=1_000)
        self._totals = {"records": 0, "duplicates": 0, "replayed": 0, "text_bytes": 0,
                        "video_bytes": 0}
        self._video_seen: dict[str, int] = {}
        self._analysed: dict[str, tuple[int, int]] = {}  # Camera to latest counter and total.
        self._inputs: set[bool] = set()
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
                if stream.analysed is not None:
                    last, total = self._analysed.get(stream.camera_id, (0, 0))
                    # A restarted laptop counts from zero again.
                    grown = stream.analysed - (last if stream.analysed >= last else 0)
                    self._analysed[stream.camera_id] = (stream.analysed, total + grown)
            self._outbox[update.node_id] = update.outbox_pending
            if update.video_bytes is not None:
                before = self._video_seen.get(update.node_id, 0)
                # A restarted laptop counts from zero again.
                grown = update.video_bytes - (before if update.video_bytes >= before else 0)
                self._totals["video_bytes"] += grown
                self._video_seen[update.node_id] = update.video_bytes
            self._refresh(now_ms)

    def ingest_from_worker(self, sample, heartbeat, *, node_token, now_ms) -> None:
        with self._lock:
            super().ingest_from_worker(
                sample, heartbeat, node_token=node_token, now_ms=now_ms
            )
            readings = [self._reading(item) for item in self._samples[sample.node_id]]
            self._history.setdefault(sample.node_id, deque(maxlen=HISTORY)).append({
                "at_ms": readings[-1].timestamp_ms,
                "cpu_pct": sample.cpu_percent,
                "forecast_pct": self._forecast(readings, now_ms),
                "inference_ms": sample.inference_ms,
                "rtt_ms": sample.rtt_ms,
            })

    @staticmethod
    def _forecast(readings: list[Reading], now_ms: int) -> float | None:
        value = forecast_cpu(readings, now_ms)
        return None if value is None else round(100 * value, 1)

    def wake_list(self, node_id: str, now_ms: int) -> list[dict]:
        """Cameras on this laptop that should be fully awake, and until when."""
        with self._lock:
            self._refresh(now_ms)
            wake = []
            for arrival in self._arrivals.pending():
                camera = self._cameras.get(arrival.target_camera_id)
                if camera is None or camera["node_id"] != node_id:
                    continue
                self._wake_served.setdefault(str(arrival.arrival_id), now_ms)
                if len(self._wake_served) > 1_000:
                    self._wake_served.popitem(last=False)
                wake.append({
                    "camera_id": arrival.target_camera_id,
                    "until_ms": arrival.deadline_ms,
                })
            return wake

    def note_bytes(self, size: int) -> None:
        with self._lock:
            self._totals["text_bytes"] += size

    def ingest_track(self, event: TrackEvent, now_ms: int) -> bool:
        """Return False for a duplicate delivery. Late replays still count."""
        with self._lock:
            self._refresh(now_ms)
            self._own(event.node_id, event.camera_id)
            key = str(event.event_id)
            if key in self._event_ids:
                self._totals["duplicates"] += 1
                return False
            self._totals["records"] += 1
            self._inputs.add(event.synthetic)
            delay = now_ms - event.timestamp_ms
            if delay > LIVE_DELIVERY_MS:
                self._totals["replayed"] += 1
            else:
                self._delays.append(max(0, delay))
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
        earlier = self._alerts.get(str(arrival.arrival_id), {})
        if arrival.status is ArrivalStatus.ARRIVED_LATE and earlier.get("status") == "missing":
            self.arrival_counts[ArrivalStatus.MISSING] -= 1  # One person has one outcome.
        served = self._wake_served.pop(str(arrival.arrival_id), None)
        if served is not None and arrival.status is ArrivalStatus.ARRIVED:
            self._wake_leads.append(max(0, arrival.resolved_at_ms - served))
        if arrival.status not in ALERT_TEXT:
            return
        title, advice = ALERT_TEXT[arrival.status]
        returned = " They may have turned back." if arrival.may_have_returned else ""
        source, target = arrival.source_camera_id, arrival.target_camera_id
        hidden = self._site.hidden_area(source, target)
        if arrival.status is ArrivalStatus.MISSING and hidden:
            advice = f"Please check: {hidden}."
        alert = {
            "id": str(arrival.arrival_id),
            "status": arrival.status.value,
            "timestamp_ms": now_ms,
            "title": title,
            "detail": f"A {arrival.label} left {self._site.camera_name(source)} and was "
            f"expected at {self._site.camera_name(target)}. {advice}{returned}",
            "hidden_area": hidden,
            "left_at_ms": arrival.left_at_ms,
            "review": earlier.get("review"),
            "source_camera_id": arrival.source_camera_id,
            "target_camera_id": arrival.target_camera_id,
            "synthetic": arrival.synthetic,
        }
        self._incidents.save(alert)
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
                self._offline_count[node_id] = self._offline_count.get(node_id, 0) + 1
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
        health = self._build_health()
        if health != self._cameras_health:
            self._cameras_health = health
            self._emit(now_ms, "camera_health", cameras=health)

    def _build_health(self) -> list[dict]:
        return [
            {
                "camera_id": camera_id,
                "kind": stream.kind,
                "pace": stream.pace,
                "target_fps": stream.target_fps,
                "analysed": stream.analysed,
                "frames_skipped": stream.frames_skipped,
                "reconnects": stream.reconnects,
            }
            for camera_id, (_, _, stream) in sorted(self._streams.items())
            if camera_id in self._cameras
        ]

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
                "camera_health": list(self._cameras_health),
                "site": site_view(self._site, self._topology),
            }

    # Operator questions -----------------------------------------------------

    def review_alert(self, alert_id: str, review: Review, now_ms: int) -> dict:
        with self._lock:
            alert = self._incidents.review(alert_id, review, now_ms)
            if alert_id in self._alerts:
                self._alerts[alert_id] = alert
                self._emit(now_ms, "alert", alert=alert)
            return alert

    def log_missed(self, note: str, now_ms: int) -> str:
        with self._lock:
            return self._incidents.log_missed(note, now_ms)

    def history(self, now_ms: int, window_ms: int = 300_000) -> dict:
        with self._lock:
            return {
                node_id: [row for row in rows if now_ms - row["at_ms"] <= window_ms]
                for node_id, rows in self._history.items()
                if node_id in self._nodes
            }

    def report(self, now_ms: int) -> dict:
        with self._lock:
            self._refresh(now_ms)
            return {
                "schema_version": 1,
                "site": self._site.name,
                "created_ms": now_ms,
                "duration_s": round((now_ms - self._started_ms) / 1000),
                "synthetic": None if not self._inputs else True in self._inputs,
                "head": machine(),
                "totals": self._totals
                | {"pictures_analysed": sum(total for _, total in self._analysed.values())},
                "delay_ms": spread(self._delays),
                "wake_lead_ms": spread(self._wake_leads),
                "arrivals": {
                    status.value: count for status, count in self.arrival_counts.items()
                }
                | {"pending": len(self._arrivals.pending())},
                "score": self._incidents.score().model_dump(),
                "nodes": [
                    {
                        "node_id": node_id,
                        "times_offline": self._offline_count.get(node_id, 0),
                    }
                    | {
                        key: spread(row[key] for row in self._history.get(node_id, ()))
                        for key in ("cpu_pct", "inference_ms", "rtt_ms")
                    }
                    for node_id in sorted(self._nodes)
                ],
                "cameras": self._cameras_health,
            }

    def close(self) -> None:
        self._incidents.close()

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

    def clip_owner(self, camera_id: str, now_ms: int) -> tuple[str, str]:
        """The laptop that holds this camera's pictures, and its address."""
        with self._lock:
            self._refresh(now_ms)
            camera = self._cameras.get(camera_id)
            if camera is None:
                raise KeyError(camera_id)
            node = self._nodes[camera["node_id"]]
            if node["status"] == "offline":
                raise ConnectionError(f"{camera['node_id']} is offline, so its pictures are out of reach")
            return camera["node_id"], node["endpoint"]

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
