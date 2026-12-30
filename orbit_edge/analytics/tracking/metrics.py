"""Metrics for comparing fixture track assignments with labeled identities."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class LabeledAssignment:
    """One observed local assignment paired with a fixture ground-truth ID."""

    camera_id: str
    ground_truth_id: str
    local_track_id: str


@dataclass(frozen=True)
class IDSwitchReport:
    """Observed assignment counts and switches for a labeled sequence."""

    observations: int
    transitions: int
    id_switches: int
    switch_rate: float | None


def measure_id_switches(assignments: Iterable[LabeledAssignment]) -> IDSwitchReport:
    """Count ID changes per camera/ground-truth identity across observations.

    A transition is each observation after the first for a given ground-truth
    identity. Repeated observations assigned to a different local ID count as
    switches. Input order is temporal order and must be supplied by the caller.
    """
    previous: dict[tuple[str, str], str] = {}
    observations = transitions = switches = 0
    for assignment in assignments:
        if (
            not assignment.camera_id
            or not assignment.ground_truth_id
            or not assignment.local_track_id
        ):
            raise ValueError("assignment identifiers must be non-empty")
        observations += 1
        key = (assignment.camera_id, assignment.ground_truth_id)
        prior_id = previous.get(key)
        if prior_id is not None:
            transitions += 1
            switches += prior_id != assignment.local_track_id
        previous[key] = assignment.local_track_id
    return IDSwitchReport(
        observations=observations,
        transitions=transitions,
        id_switches=switches,
        switch_rate=switches / transitions if transitions else None,
    )
