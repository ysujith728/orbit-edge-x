"""Validated inputs and outputs for the v1 placement contract."""

from enum import StrEnum
from itertools import pairwise
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from orbit_edge.handover.models import HandoverHint, Identifier, Timestamp, Version

Fraction = Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)]
PositiveTime = Annotated[int, Field(strict=True, gt=0)]


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True)


class Mode(StrEnum):
    STATIC = "static"
    REACTIVE = "reactive"
    PREDICTIVE = "predictive"


class Reading(Contract):
    timestamp_ms: Timestamp
    cpu_pct: Annotated[float, Field(strict=True, ge=0, le=100)] | None
    available_memory_bytes: Timestamp | None
    queue_depth: Timestamp | None


class Worker(Contract):
    node_id: Identifier
    heartbeat_ms: Timestamp
    active: bool = True
    draining: bool = False
    providers: frozenset[Identifier]
    models: frozenset[Identifier]
    cameras: frozenset[Identifier] = frozenset()
    payload_refs: frozenset[Identifier] = frozenset()
    history: tuple[Reading, ...] = Field(min_length=1, max_length=120)
    inference_ms: PositiveTime
    warmup_ms: Timestamp = 0
    goodput_bytes_per_s: PositiveTime | None = None
    rtt_ms: Timestamp | None = None
    queue_limit: PositiveTime = 16

    @model_validator(mode="after")
    def check_history(self):
        if any(a.timestamp_ms >= b.timestamp_ms for a, b in pairwise(self.history)):
            raise ValueError("history must be in strictly increasing timestamp order")
        return self


class Task(Contract):
    task_id: UUID
    source_node: Identifier
    model: Identifier
    provider: Identifier
    deadline_ms: Timestamp
    required_memory_bytes: Timestamp
    payload_ref: Identifier | None = None
    payload_bytes: Timestamp = 0
    previous_assignment_ms: Timestamp | None = None
    allow_remote: bool = True


class PlacementRequest(Contract):
    schema_version: Version = 1
    now_ms: Timestamp
    task: Task
    workers: tuple[Worker, ...] = Field(max_length=256)
    mode: Mode = Mode.PREDICTIVE
    rotation: Timestamp = 0
    leader_epoch: Timestamp
    assignment_epoch: Timestamp
    hint: HandoverHint | None = None

    @model_validator(mode="after")
    def unique_nodes(self):
        if len({worker.node_id for worker in self.workers}) != len(self.workers):
            raise ValueError("duplicate worker IDs")
        return self


class ScoreComponents(Contract):
    completion_ms: Timestamp
    normalized_completion: Fraction
    current_cpu: Fraction
    predicted_cpu: Fraction
    memory_pressure: Fraction
    transfer_cost: Fraction
    hint_applied: bool
    score: Fraction


class Alternative(Contract):
    node_id: Identifier
    reason: str
    scores: ScoreComponents | None = None


class PlacementDecision(Contract):
    schema_version: Version = 1
    decision_id: UUID
    task_id: UUID
    chosen_node: Identifier | None
    alternatives: tuple[Alternative, ...]
    score_components: ScoreComponents | None
    reason: str
    leader_epoch: Timestamp
    assignment_epoch: Timestamp
    expires_at_ms: Timestamp
