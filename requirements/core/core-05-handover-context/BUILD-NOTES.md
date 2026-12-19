# CORE-05 — Build notes

Status: Standalone acceptance reviewed and merged · owner Sujith · assigned peer reviewer Bhavith

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-19 | [PR #21](https://github.com/ysujith728/orbit-edge-x/pull/21), `b92bc9b`, `b1110a7` | Windows/Python 3.13.2; 15 CORE-05 tests, 51 full-suite tests, 3 unittest starter tests; CI Python 3.11/3.13 passed | Peer review; real camera integration through INT-03 and scheduler context through INT-04 |
| 2026-12-19 | [PR #21](https://github.com/ysujith728/orbit-edge-x/pull/21), review fix `8bd12c4`, merged `363d61c` | 19 CORE-05 tests; 76 combined Python tests and 3 unittest checks passed. [Python 3.11/3.13 CI](https://github.com/ysujith728/orbit-edge-x/actions/runs/50516811838) passed. Owner-authorized review and merge; issue #6 closed | INT-03/INT-04 await their other prerequisite cores |

## Reproduction and observations

Use `main` at or after merged commit `363d61c`. Run `python -m pytest -q tests/handover` and `python -m orbit_edge.handover`. Five labeled synthetic journeys produced four correct mapped predictions and one no-route abstention (top-1 0.8 and coverage 0.8). These fixture values validate expected algorithm behavior only. Tests exercise ambiguous routes, direction/history/travel-time scoring, scoped track IDs, duplicate/expired/stale hints and validation. Review fixes exclude expired and direction-incompatible alternatives from viable ranking and validate output hint target and time window. Track box coordinates must be normalized at the adapter; actual camera route data will calibrate confidence and transit-time ranges.
