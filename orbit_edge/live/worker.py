"""One edge laptop: read cameras, detect, track, remember locally, report metadata."""

import json
import queue
import time
from collections import deque
from collections.abc import Mapping
from http.client import HTTPException
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import psutil

from orbit_edge.analytics.tracking import DetectionFrame, LocalTracker
from orbit_edge.clips import Box, ClipStore
from orbit_edge.clips.ghost import GhostMaker, PoseEstimator
from orbit_edge.clips.http import ClipRoutes
from orbit_edge.handover.models import TrackEvent
from orbit_edge.pacing import Pace, PaceConfig, Pacer
from orbit_edge.reliability.outbox import DurableOutbox, OutboxConfig, RefusedForever
from orbit_edge.search import SightingIndex
from orbit_edge.search.colour import dominant_colour
from orbit_edge.search.http import create_search_server
from src.edge_ai.detector import Detector
from src.edge_ai.inference import InferenceRunner
from src.edge_ai.video_source import steady_ms
from src.resource_management.runtime import WorkloadMetrics, periodic_samples

from .turns import Turns

HTTP_TIMEOUT_S = 3
WAKE_POLL_S = 0.5
REPORT_S = 1.5  # The Head doubts a laptop after 2 s, so report a little faster.
# The Head may be away for longer than the default five attempts allow, so
# events are only attempted while it answers and are kept until the size limit.
OUTBOX = OutboxConfig(max_attempts=1_000_000, max_delay_ms=2_000)


class EnrollmentRefused(RuntimeError):
    """The join token was rejected; retrying cannot help."""


class HeadClock:
    """Estimate Head time so laptop clocks need not match. Trusts the fastest reply."""

    def __init__(self) -> None:
        self._samples: deque[tuple[float, float]] = deque(maxlen=10)
        self.offset_ms = 0.0

    def update(self, sent_ms: float, received_ms: float, head_ms: int) -> None:
        self._samples.append(
            (received_ms - sent_ms, head_ms - (sent_ms + received_ms) / 2)
        )
        self.offset_ms = min(self._samples)[1]

    def now_ms(self) -> int:
        return int(steady_ms() + self.offset_ms)

    def forget(self) -> None:
        """Measure again, for example after the Head's clock was corrected."""
        self._samples.clear()


class EdgeWorker:
    def __init__(
        self,
        *,
        node_id: str,
        head_url: str,
        join_token: str,
        node_token: str,
        cameras: Mapping[str, tuple[Any, str]],
        detector: Detector,
        model: str,
        data_dir: Path,
        host: str = "127.0.0.1",
        advertise: str | None = None,
        port: int = 0,
        pace: PaceConfig | None = None,
        synthetic: bool = False,
        clips: ClipStore | None = None,
        pose: PoseEstimator | None = None,
    ) -> None:
        if not cameras:
            raise ValueError("a worker needs at least one camera")
        self.node_id = node_id
        self.head_url = head_url.rstrip("/")
        self.cameras = dict(cameras)
        self.synthetic = synthetic
        self.model = model
        self.clock = HeadClock()
        self.head_reachable = False
        self.dropped_before_outbox = 0
        self.events_refused = 0
        self.camera_errors: dict[str, str] = {}
        self.head_error: str | None = None
        # Track numbers restart with the program. This keeps old and new people apart.
        self._run = uuid4().hex[:6]
        self._join_token = join_token
        self._node_token = node_token
        self._detector = detector
        self._detector_lock = Turns()
        self._waiting = 0
        self._waiting_lock = Lock()
        config = pace or PaceConfig()
        self._pacers = {camera_id: Pacer(config) for camera_id in self.cameras}
        self._paces = {
            camera_id: Pace("on_guard", config.active_fps) for camera_id in self.cameras
        }
        self._nudges = {camera_id: Event() for camera_id in self.cameras}
        self._reported_paces: dict[str, str] = {}
        self._analysed = dict.fromkeys(self.cameras, 0)
        self._session: str | None = None
        self._stop = Event()
        self._online = Event()
        self._events: queue.Queue[TrackEvent] = queue.Queue(maxsize=1_000)
        self._outbox_pending: int | None = None
        self._inference_ms: float | None = None
        self._rtt_ms: float | None = None
        data_dir.mkdir(parents=True, exist_ok=True)
        self._outbox_path = data_dir / f"{node_id}-outbox.sqlite"
        self.index = SightingIndex(data_dir / f"{node_id}-sightings.sqlite")
        self.clips = clips
        self._server = create_search_server(
            host, port, join_token, self.index,
            ClipRoutes(
                clips, join_token, self.clock.now_ms,
                GhostMaker(pose, self._detector_lock) if pose else None,
            ) if clips else None,
        )
        self.endpoint = f"http://{advertise or host}:{self._server.server_port}"
        self._threads = [
            Thread(target=self._server.serve_forever, daemon=True),
            Thread(target=self._report, daemon=True),
            Thread(target=self._deliver, daemon=True),
            Thread(target=self._listen, daemon=True),
            *(
                Thread(target=self._watch, args=(camera_id, source), daemon=True)
                for camera_id, (source, _) in self.cameras.items()
            ),
        ]

    # HTTP -------------------------------------------------------------------

    def _post(self, path: str, body: dict, token: str, **headers: str) -> dict:
        request = Request(
            self.head_url + path,
            data=json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                **headers,
            },
        )
        sent, start = steady_ms(), time.perf_counter()
        try:
            with urlopen(request, timeout=HTTP_TIMEOUT_S) as response:
                reply = json.load(response)
        except HTTPException as error:
            raise ConnectionError("the Head's reply was cut off") from error
        elapsed = (time.perf_counter() - start) * 1000
        if "head_time_ms" in reply:
            self._rtt_ms = elapsed
            self.clock.update(sent, sent + elapsed, reply["head_time_ms"])
        return reply

    def _register(self) -> None:
        try:
            reply = self._post(
                "/v1/nodes/register",
                {
                    "node_id": self.node_id,
                    "endpoint": self.endpoint,
                    "capabilities": {
                        "cpu_cores": psutil.cpu_count(),
                        "memory_bytes": psutil.virtual_memory().total,
                        "providers": ["cpu"],
                        "models": [self.model],
                    },
                    "cameras": list(self.cameras),
                },
                self._join_token,
                **{"X-Node-Token": self._node_token},
            )
        except HTTPError as error:
            if error.code == 401:
                raise EnrollmentRefused("the Head refused this join token") from error
            self.head_error = f"{error.code}: {error.read(300).decode(errors='replace')}"
            raise
        self._session = reply["session_id"]
        self.head_error = None

    # Threads ----------------------------------------------------------------

    def _workload(self) -> WorkloadMetrics:
        return WorkloadMetrics(
            queue_depth=self._waiting, inference_ms=self._inference_ms, rtt_ms=self._rtt_ms
        )

    def _report(self) -> None:
        samples = periodic_samples(
            self.node_id, workload=self._workload, period_s=REPORT_S,
            wait=lambda s: self._stop.wait(s),
        )
        for sample in samples:
            if self._stop.is_set():
                return
            try:
                if self._session is None:
                    self._register()
                self._send_health(sample)
                self.head_reachable = True
                self._online.set()
            except EnrollmentRefused:
                self.camera_errors["head"] = "enrollment_refused"
                self._go_offline()
                return
            except HTTPError as error:
                if error.code in {401, 409}:
                    self._session = None
                    self.clock.forget()
                self._go_offline()
            except (OSError, ValueError):
                self._go_offline()

    def _go_offline(self) -> None:
        self.head_reachable = False
        self._online.clear()

    def _send_health(self, sample) -> None:
        body = sample.model_dump(mode="json")
        # Report in Head time; a small margin keeps rounding out of the future.
        age_ms = max(0, time.time() * 1000 - sample.timestamp.timestamp() * 1000)
        stamp = self.clock.now_ms() - age_ms - 5
        body["timestamp"] = time.strftime(
            "%Y-%m-%dT%H:%M:%S", time.gmtime(stamp / 1000)
        ) + f".{int(stamp % 1000):03d}Z"
        self._post(
            "/v1/telemetry",
            {
                "heartbeat": {"session_id": self._session, "sequence": sample.sample_seq},
                "telemetry": body,
            },
            self._node_token,
        )
        self._send_streams()

    def _send_streams(self) -> None:
        paces = {camera_id: pace.state for camera_id, pace in self._paces.items()}
        streams = []
        for camera_id, (source, kind) in self.cameras.items():
            stats = source.stats()
            streams.append({
                "camera_id": camera_id,
                "kind": kind,
                "status": "reconnecting" if camera_id in self.camera_errors else stats.status,
                "fps": stats.fps,
                "frames_received": stats.frames_received,
                "frames_skipped": stats.frames_skipped,
                "reconnects": stats.reconnects,
                "pace": self._paces[camera_id].state,
                "target_fps": self._paces[camera_id].fps,
                "analysed": self._analysed[camera_id],
            })
        self._post(
            "/v1/streams",
            {
                "node_id": self.node_id,
                "session_id": self._session,
                "streams": streams,
                "outbox_pending": self._outbox_pending,
                "video_bytes": self.clips.sent_bytes if self.clips else None,
            },
            self._node_token,
        )
        self._reported_paces = paces

    def _listen(self) -> None:
        """Ask often whether someone is expected, so a camera wakes in time."""
        while not self._stop.wait(WAKE_POLL_S):
            session = self._session
            if session is None or not self._online.is_set():
                continue
            try:
                reply = self._post(
                    "/v1/wake",
                    {"node_id": self.node_id, "session_id": session},
                    self._node_token,
                )
                for item in reply["wake"]:
                    pacer = self._pacers.get(item["camera_id"])
                    if pacer and pacer.wake(item["until_ms"]):
                        self._nudges[item["camera_id"]].set()
                # Show a camera waking up now, not at the next health report.
                current = {camera: pace.state for camera, pace in self._paces.items()}
                if current != self._reported_paces:
                    self._send_streams()
            except (OSError, ValueError, KeyError, TypeError):
                continue  # The health report decides whether the Head is away.

    def _send_event(self, payload: dict) -> dict:
        session = self._session
        if session is None or not self._online.is_set():
            raise ConnectionError("the Head is away")
        try:
            return self._post(
                "/v1/tracks", payload, self._node_token, **{"X-Session-Id": session}
            )
        except HTTPError as error:
            if error.code == 400:
                raise RefusedForever("the Head will not accept this record") from error
            raise
        except OSError:
            self._go_offline()  # Stop here instead of waiting for every queued record in turn.
            raise

    def _deliver(self) -> None:
        with DurableOutbox(self._outbox_path, OUTBOX) as outbox:
            while not self._stop.is_set():
                try:
                    self._keep(outbox, self._events.get(timeout=0.1))
                    while True:
                        self._keep(outbox, self._events.get_nowait())
                except queue.Empty:
                    pass
                if self._online.is_set():
                    summary = outbox.flush(self._send_event, limit=20)
                    self.events_refused += summary.refused
                    if summary.attempted and not (
                        summary.acknowledged + summary.duplicates + summary.refused
                    ):
                        self._go_offline()
                self._outbox_pending = outbox.stats().pending_count

    def _keep(self, outbox: DurableOutbox, event: TrackEvent) -> None:
        if outbox.enqueue(event).status == "rejected":
            self.dropped_before_outbox += 1

    def _watch(self, camera_id: str, source: Any) -> None:
        runner = InferenceRunner(
            self.node_id, source, self._detector, synthetic=self.synthetic
        )
        tracker = LocalTracker()
        pacer, nudge = self._pacers[camera_id], self._nudges[camera_id]
        while not self._stop.is_set():
            started = time.monotonic()
            frame = source.read(0.5)
            if frame is None:
                continue
            try:
                self._count_waiting(1)
                with self._detector_lock:
                    self._count_waiting(-1)
                    detected = runner.infer_frame(frame)
                    self._inference_ms = runner.last_inference_ms
                self._analysed[camera_id] += 1
                self._track(tracker, frame, detected, self._analysed[camera_id])
                if detected.detections:
                    pacer.saw_something(self.clock.now_ms())
                self.camera_errors.pop(camera_id, None)
            except Exception as error:  # noqa: BLE001 - one bad frame must not stop a camera
                self.camera_errors[camera_id] = type(error).__name__
            pace = pacer.decide(self.clock.now_ms(), head_reachable=self.head_reachable)
            self._paces[camera_id] = pace
            nudge.wait(max(0.0, 1 / pace.fps - (time.monotonic() - started)))
            nudge.clear()

    def _count_waiting(self, change: int) -> None:
        """Frames that are ready but waiting for the shared detector."""
        with self._waiting_lock:
            self._waiting += change

    def _track(self, tracker: LocalTracker, frame, detected, analysed: int) -> None:
        """Number analysed frames, not captured ones: skipped frames are not misses."""
        clipped = tuple(
            item.model_copy(update={"bbox_xyxy": (
                item.bbox_xyxy[0], item.bbox_xyxy[1],
                min(item.bbox_xyxy[2], frame.width), min(item.bbox_xyxy[3], frame.height),
            )})
            for item in detected.detections
        )
        result = tracker.update(DetectionFrame(
            node_id=self.node_id,
            camera_id=frame.camera_id,
            frame_seq=analysed,
            timestamp_ms=frame.captured_at_ms,
            width=frame.width,
            height=frame.height,
            detections=clipped,
            synthetic=self.synthetic,
        ))
        boxes = []
        for event in result.events:
            x1, y1, x2, y2 = event.bbox
            box = (x1 * frame.width, y1 * frame.height, x2 * frame.width, y2 * frame.height)
            stamped = event.model_copy(update={
                "event_id": uuid4(),
                "local_track_id": f"{self._run}-{event.local_track_id}",
                "timestamp_ms": max(0, int(event.timestamp_ms + self.clock.offset_ms)),
            })
            colour = dominant_colour(frame.pixels, box, event.label)
            self.index.record(stamped, colour)
            boxes.append(Box(stamped.local_track_id, event.label, colour, event.bbox))
            try:
                self._events.put_nowait(stamped)
            except queue.Full:
                self.dropped_before_outbox += 1
        if self.clips:
            at_ms = max(0, int(frame.captured_at_ms + self.clock.offset_ms))
            self.clips.add(frame.camera_id, at_ms, frame.pixels, tuple(boxes))

    # Lifecycle --------------------------------------------------------------

    def start(self) -> None:
        for thread in self._threads:
            thread.start()

    def status(self) -> dict:
        return {
            "node_id": self.node_id,
            "head_reachable": self.head_reachable,
            "events_waiting": self._outbox_pending,
            "head_error": self.head_error,
            "events_dropped": self.dropped_before_outbox,
            "events_refused": self.events_refused,
            "inference_ms": self._inference_ms,
            "rtt_ms": self._rtt_ms,
            "clock_offset_ms": round(self.clock.offset_ms, 1),
            "errors": dict(self.camera_errors),
            "analysed": dict(self._analysed),
            "pace": {camera_id: pace.state for camera_id, pace in self._paces.items()},
            "cameras": {
                camera_id: vars(source.stats()) for camera_id, (source, _) in self.cameras.items()
            },
        }

    def stop(self) -> None:
        self._stop.set()
        for nudge in self._nudges.values():
            nudge.set()
        self._server.shutdown()
        self._server.server_close()
        for source, _ in self.cameras.values():
            source.close()
        for thread in self._threads:
            thread.join(timeout=5)
        if not self._events.empty():
            with DurableOutbox(self._outbox_path, OUTBOX) as outbox:
                while not self._events.empty():
                    self._keep(outbox, self._events.get_nowait())
        self.index.close()
        if self.clips:
            self.clips.clear()
