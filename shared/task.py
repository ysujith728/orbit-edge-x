"""Version 1 contracts for portable task assignments and status reports."""

from enum import StrEnum
from typing import Annotated

from pydantic import Field

from shared._resource_event import Identifier, ResourceEvent


class TaskState(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskAssignment(ResourceEvent):
    task_id: Identifier
    attempt_id: Annotated[int, Field(gt=0, strict=True)]
    clip_id: Identifier
    task_type: Identifier


class TaskStatus(ResourceEvent):
    task_id: Identifier
    attempt_id: Annotated[int, Field(gt=0, strict=True)]
    state: TaskState
    error: Identifier | None = None
