"""Per-camera short-lived object tracking (CORE-06)."""

from .fixtures import crossing_fixture, evaluate_crossing_fixture
from .metrics import IDSwitchReport, LabeledAssignment, measure_id_switches
from .tracker import (
    DetectionFrame,
    LocalTracker,
    StaleFrameError,
    TrackExit,
    TrackingResult,
)

__all__ = [
    "DetectionFrame",
    "IDSwitchReport",
    "LabeledAssignment",
    "LocalTracker",
    "StaleFrameError",
    "TrackExit",
    "TrackingResult",
    "crossing_fixture",
    "evaluate_crossing_fixture",
    "measure_id_switches",
]
