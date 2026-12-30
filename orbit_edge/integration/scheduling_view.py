"""Compose CORE-01, CORE-03 and CORE-07 into the CORE-09 dashboard contract."""

from collections import deque
from threading import RLock

from orbit_edge.cluster.models import Heartbeat, NodeRegistration, SessionRequest
from orbit_edge.cluster.registry import ClusterRegistry, ConflictError
from orbit_edge.handover.models import HandoverHint
from orbit_edge.scheduler.models import (
    Alternative,
    PlacementRequest,
    Reading,
    Task,
    Worker,
)
from orbit_edge.scheduler.placement import MemoryReservations, place
from shared.telemetry import RuntimeTelemetry


class CursorExpired(ValueError):
    pass


class SchedulingView:
    """Local single-head adapter. Ingest only from trusted worker-session adapters."""

    def __init__(self, registry: ClusterRegistry):
        self.registry = registry
        self.reservations = MemoryReservations()
        self._lock = RLock()
        self._samples: dict[str, deque[RuntimeTelemetry]] = {}
        self._nodes: dict[str, dict] = {}
        self._cameras: dict[str, dict] = {}
        self._activity: deque[dict] = deque(maxlen=100)
        self._deltas: deque[dict] = deque(maxlen=512)
        self._sequence = 0

    def _emit(self, now_ms, kind, **fields):
        self._sequence += 1
        self._deltas.append(
            {
                "schema_version": 1,
                "sequence": self._sequence,
                "timestamp_ms": now_ms,
                "kind": kind,
                **fields,
            }
        )

    @staticmethod
    def _reading(sample):
        return Reading(
            timestamp_ms=int(sample.timestamp.timestamp() * 1_000),
            cpu_pct=sample.cpu_percent,
            available_memory_bytes=round(sample.available_memory_mb * 1_000_000)
            if sample.available_memory_mb is not None
            else None,
            queue_depth=sample.queue_depth,
        )

    def _refresh(self, now_ms):
        inventory = self.registry.snapshot()
        nodes = {}
        for raw in inventory["nodes"]:
            node_id = raw["node_id"]
            history = self._samples.get(node_id)
            telemetry = None
            if history:
                sample = history[-1]
                telemetry = self._reading(sample).model_dump() | {
                    "gpu_pct": sample.gpu_percent
                }
            nodes[node_id] = raw | {"telemetry": telemetry}
        cameras = {raw["camera_id"]: raw for raw in inventory["cameras"]}
        for node_id in self._nodes.keys() - nodes.keys():
            self._samples.pop(node_id, None)
            self._emit(now_ms, "node_remove", node_id=node_id)
        for key, node in nodes.items():
            if self._nodes.get(key) != node:
                self._emit(now_ms, "node_upsert", node=node)
        for camera_id in self._cameras.keys() - cameras.keys():
            self._emit(now_ms, "camera_remove", camera_id=camera_id)
        for key, camera in cameras.items():
            if self._cameras.get(key) != camera:
                self._emit(now_ms, "camera_upsert", camera=camera)
        self._nodes, self._cameras = nodes, cameras

    def ingest(self, sample: RuntimeTelemetry, now_ms: int) -> bool:
        with self._lock:
            self._refresh(now_ms)
            node = self._nodes.get(sample.node_id)
            if not node or node["status"] not in {"active", "draining"}:
                return False
            history = self._samples.setdefault(sample.node_id, deque(maxlen=8))
            stamp = self._reading(sample).timestamp_ms
            if not 0 <= now_ms - stamp <= 6_000:
                return False
            if history and (
                sample.sample_seq <= history[-1].sample_seq
                or stamp <= self._reading(history[-1]).timestamp_ms
            ):
                return False
            history.append(sample)
            self._refresh(now_ms)
            return True

    def enroll(
        self, registration: NodeRegistration, *, join_token: str, node_token: str
    ) -> dict:
        with self._lock:
            session = self.registry.register(
                registration,
                join_token=join_token,
                node_token=node_token,
            )
            self.reset_worker_session(registration.node_id)
            return session

    def ingest_from_worker(
        self,
        sample: RuntimeTelemetry,
        heartbeat: Heartbeat,
        *,
        node_token: str,
        now_ms: int,
    ) -> None:
        with self._lock:
            stamp = self._reading(sample).timestamp_ms
            history = self._samples.get(sample.node_id)
            if (
                heartbeat.sequence != sample.sample_seq
                or not 0 <= now_ms - stamp <= 6_000
                or (history and stamp <= self._reading(history[-1]).timestamp_ms)
            ):
                raise ConflictError("incompatible sequence or stale telemetry")
            self.registry.heartbeat(sample.node_id, heartbeat, node_token=node_token)
            self._samples.setdefault(sample.node_id, deque(maxlen=8)).append(sample)
            self._refresh(now_ms)

    def drain(
        self, node_id: str, session: SessionRequest, *, node_token: str, now_ms: int
    ) -> dict:
        with self._lock:
            result = self.registry.drain(node_id, session, node_token=node_token)
            self._refresh(now_ms)
            return result

    def reset_worker_session(self, node_id: str) -> None:
        """Call after the registry accepts a fresh session for a known worker."""
        with self._lock:
            self._samples.pop(node_id, None)

    def _workers(self) -> tuple[list[Worker], list[Alternative]]:
        """Scheduler inputs for usable nodes, and a reason for each unusable one."""
        workers = []
        missing = []
        for node_id, node in self._nodes.items():
            history = self._samples.get(node_id)
            if not node["schedulable"]:
                missing.append(
                    Alternative(
                        node_id=node_id, reason="inactive_or_stale_heartbeat"
                    )
                )
                continue
            if not history or history[-1].inference_ms is None:
                missing.append(
                    Alternative(
                        node_id=node_id,
                        reason="missing_telemetry_or_inference_timing",
                    )
                )
                continue
            worker = Worker(
                node_id=node_id,
                heartbeat_ms=node["last_seen_ms"],
                active=node["schedulable"],
                draining=node["status"] == "draining",
                providers=node["capabilities"]["providers"],
                models=node["capabilities"]["models"],
                cameras=node["cameras"],
                history=tuple(self._reading(sample) for sample in history),
                inference_ms=max(1, round(history[-1].inference_ms)),
                rtt_ms=round(history[-1].rtt_ms)
                if history[-1].rtt_ms is not None
                else None,
            )
            workers.append(worker)
        return workers, missing

    def schedule(
        self,
        task: Task,
        now_ms: int,
        *,
        leader_epoch: int,
        assignment_epoch: int,
        hint: HandoverHint | None = None,
    ):
        with self._lock:
            self._refresh(now_ms)
            workers, missing = self._workers()
            request = PlacementRequest(
                task=task,
                now_ms=now_ms,
                workers=workers,
                leader_epoch=leader_epoch,
                assignment_epoch=assignment_epoch,
                hint=hint,
            )
            decision = place(request, self.reservations)
            alternatives = tuple(
                sorted(
                    (*decision.alternatives, *missing), key=lambda entry: entry.node_id
                )
            )
            decision = decision.model_copy(update={"alternatives": alternatives})
            reasons = [f"{entry.node_id}: {entry.reason}" for entry in alternatives]
            activity = {
                "id": str(decision.decision_id),
                "node_id": decision.chosen_node,
                "kind": "decision",
                "timestamp_ms": now_ms,
                "title": decision.reason,
                "detail": f"Task {task.task_id}. " + ", ".join(reasons)[:4000],
            }
            self._activity.append(activity)
            self._emit(now_ms, "activity", activity=activity)
            return decision

    def snapshot(self, now_ms: int) -> dict:
        with self._lock:
            self._refresh(now_ms)
            return {
                "schema_version": 1,
                "sequence": self._sequence,
                "timestamp_ms": now_ms,
                "leader_id": None,
                "nodes": list(self._nodes.values()),
                "cameras": list(self._cameras.values()),
                "activity": list(self._activity),
            }

    def events_after(self, sequence: int, now_ms: int) -> list[dict]:
        with self._lock:
            self._refresh(now_ms)
            earliest = (
                self._deltas[0]["sequence"] if self._deltas else self._sequence + 1
            )
            if not earliest - 1 <= sequence <= self._sequence:
                raise CursorExpired("take a new dashboard snapshot")
            return [event for event in self._deltas if event["sequence"] > sequence]
