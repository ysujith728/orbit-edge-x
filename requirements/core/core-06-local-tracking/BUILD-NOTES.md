# CORE-06 — Build notes

Status: Implemented; standalone acceptance cases verified · owner Bhavith · peer reviewer Sujith

## Implementation

The module lives in `orbit_edge/analytics/tracking/`. It validates fixture or
CORE-02 `DetectionEvent` input, converts pixel boxes to the existing CORE-05
normalized `TrackEvent` contract, and keeps state per node/camera. Association
uses predicted boxes from smoothed constant-velocity center estimates, a
label-aware IoU/centroid gate, and deterministic greedy one-to-one matching.
Tracks emit `TrackExit` records after configured missed-frame/age limits or a
source restart. Source restart resets the per-camera ID sequence. No cross-
camera re-identification is implemented.

The labeled `crossing_fixture()` contains five synthetic frames and two
ground-truth identities. `measure_id_switches` counts changes in local IDs
between consecutive observations of each `(camera_id, ground_truth_id)`;
switch rate is `id_switches / transitions` (null when there are no transitions).
Observed result: 10 observations, 8 transitions, 0 ID switches, rate 0.0.
This is fixture evidence only, not a real-camera accuracy claim.

## Verification evidence

Environment: macOS, Python 3.11.17, local `.venv-edge-ai` environment.

| Command | Result |
|---|---|
| `.venv-edge-ai/bin/python -m pytest tests/tracking -q` | 14 passed |
| `.venv-edge-ai/bin/python -m pytest tests/edge_ai tests/handover -q` | 37 passed |
| `.venv-edge-ai/bin/python -m pytest tests/tracking tests/edge_ai tests/handover -q` | 51 passed |
| `.venv-edge-ai/bin/python -m pytest -q` (loopback permitted) | 120 passed |
| `.venv-edge-ai/bin/ruff check orbit_edge/analytics/tracking tests/tracking` | passed |
| `.venv-edge-ai/bin/ruff format --check orbit_edge/analytics/tracking tests/tracking` | passed |
| `.venv-edge-ai/bin/python -c 'from orbit_edge.analytics.tracking import evaluate_crossing_fixture; print(evaluate_crossing_fixture())'` | `IDSwitchReport(observations=10, transitions=8, id_switches=0, switch_rate=0.0)` |
| `.venv-edge-ai/bin/python -m compileall -q orbit_edge/analytics/tracking` | passed |
| `git diff --check` | passed |

The sandboxed full-suite attempt could not bind loopback for existing HTTP tests;
the full suite passed when run with loopback permission. Repository-wide Ruff
still reports pre-existing findings in unrelated CORE-01, CORE-05, and prototype
files. CORE-06 scoped lint and format checks pass. No unrelated files were
changed to address those findings.

## Acceptance audit

| Criterion | Status | Evidence |
|---|---|---|
| C06-T01: fixture input, TrackEvent, lifecycle, ID metrics | COMPLETE | `tests/tracking/test_tracker.py`; CORE-05 contract validation; crossing fixture report |
| C06-T02: movement, crossing, missed frame, stale input, restart, ID switches | COMPLETE | Dedicated tracker tests and labeled crossing fixture measurement |
| C06-T03: standalone component with invocation, fixture and output | COMPLETE | `orbit_edge/analytics/tracking/README.md`; Python invocation above; no peer service required |

## Integration status and limitations

CORE-02 adapter support is present through `DetectionFrame.from_detection_event`,
but deployment wiring from live inference remains an integration task. Frame
width and height must accompany the DetectionEvent because the shared detection
contract carries pixel boxes without dimensions. Matching is a local heuristic;
occlusion, appearance-based identity, camera handover, and real-clip ID-switch
evidence are outside this module's current evidence. INT-03 remains downstream.
