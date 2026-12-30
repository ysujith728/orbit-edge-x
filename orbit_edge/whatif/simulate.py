"""Remove one laptop on paper and ask the real scheduler where its cameras would go."""

from collections.abc import Sequence
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict

from orbit_edge.handover.models import Identifier, Timestamp
from orbit_edge.scheduler.models import PlacementRequest, Task, Worker
from orbit_edge.scheduler.placement import MemoryReservations, place

DEADLINE_MS = 2_000
MEMORY_BYTES = 256 * 1024**2


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True)


class CameraSource(Contract):
    """``portable`` is true only when another laptop can open the same stream."""

    camera_id: Identifier
    node_id: Identifier
    portable: bool


class CameraOutcome(Contract):
    camera_id: Identifier
    moves_to: Identifier | None
    reason: str
    rejected: dict[str, str]


class WhatIfReport(Contract):
    failed_node: Identifier
    at_ms: Timestamp
    verdict: str
    cameras: tuple[CameraOutcome, ...]
    simulated: bool = True


def _busier(worker: Worker) -> Worker:
    """Count the camera just moved, so the next one sees less room."""
    last = worker.history[-1]
    if last.queue_depth is None:
        return worker
    last = last.model_copy(update={"queue_depth": last.queue_depth + 1})
    return worker.model_copy(update={"history": (*worker.history[:-1], last)})


def what_if(
    failed_node: str,
    workers: Sequence[Worker],
    cameras: Sequence[CameraSource],
    now_ms: int,
    *,
    model: str,
    provider: str = "cpu",
) -> WhatIfReport:
    """Pure rehearsal: no reservation, command or live state is touched."""
    known = {worker.node_id for worker in workers} | {c.node_id for c in cameras}
    if failed_node not in known:
        raise ValueError("unknown node")
    survivors = {w.node_id: w for w in workers if w.node_id != failed_node}
    outcomes = []
    for camera in sorted(cameras, key=lambda item: item.camera_id):
        if camera.node_id != failed_node:
            continue
        if not camera.portable:
            outcomes.append(
                CameraOutcome(
                    camera_id=camera.camera_id, moves_to=None,
                    reason="built_in_camera_lost", rejected={},
                )
            )
            continue
        decision = place(
            PlacementRequest(
                now_ms=now_ms,
                task=Task(
                    task_id=uuid5(NAMESPACE_URL, f"what-if:{failed_node}:{camera.camera_id}"),
                    source_node=failed_node,
                    model=model,
                    provider=provider,
                    deadline_ms=now_ms + DEADLINE_MS,
                    required_memory_bytes=MEMORY_BYTES,
                ),
                workers=tuple(survivors.values()),
                leader_epoch=0,
                assignment_epoch=0,
            ),
            MemoryReservations(),
        )
        chosen = decision.chosen_node
        if chosen:
            survivors[chosen] = _busier(survivors[chosen])
        outcomes.append(
            CameraOutcome(
                camera_id=camera.camera_id,
                moves_to=chosen,
                reason="would_move" if chosen else "no_laptop_has_room",
                rejected={
                    item.node_id: item.reason
                    for item in decision.alternatives
                    if item.reason not in {"selected", "eligible"}
                },
            )
        )
    lost = sum(outcome.moves_to is None for outcome in outcomes)
    verdict = (
        "no_cameras_affected" if not outcomes
        else "all_cameras_covered" if not lost
        else "all_cameras_lost" if lost == len(outcomes)
        else "some_cameras_lost"
    )
    return WhatIfReport(
        failed_node=failed_node, at_ms=now_ms, verdict=verdict, cameras=tuple(outcomes)
    )
