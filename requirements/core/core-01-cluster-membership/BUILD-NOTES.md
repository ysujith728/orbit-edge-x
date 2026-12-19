# CORE-01 — Build notes

Status: Implementation and acceptance tests submitted in draft · owner Sujith · peer reviewer Harshith

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-19 | [PR #20](https://github.com/ysujith728/orbit-edge-x/pull/20), `8c99992`, `7de4110` | Windows/Python 3.13.2; 16 CORE-01 tests, 52 full-suite tests, 3 unittest starter tests; CI Python 3.11/3.13 passed | Peer review and merge, then INT-01/INT-02 when all prerequisites complete |

## Reproduction and observations

Use branch `feature/core-01-cluster-membership`. Run `python -m pytest -q tests/cluster` and `python -m orbit_edge.cluster demo`. The standalone fake-clock fixture registered 3 nodes and 3 cameras, with active/suspected/offline states at six simulated seconds and revision 10. Loopback HTTP verified authenticated enrollment, status transitions, stale/duplicate heartbeat rejection and graceful removal. Persisted worker identity survived concurrent initialization and restart. Real multi-device LAN integration belongs to INT-01; replicated Head state and TLS deployment remain later work.
