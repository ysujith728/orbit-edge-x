# CORE-01 — Build notes

Status: Standalone acceptance reviewed and merged · owner Sujith · assigned peer reviewer Harshith

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-19 | [PR #20](https://github.com/ysujith728/orbit-edge-x/pull/20), `8c99992`, `7de4110` | Windows/Python 3.13.2; 16 CORE-01 tests, 52 full-suite tests, 3 unittest starter tests; CI Python 3.11/3.13 passed | Peer review and merge, then INT-01/INT-02 when all prerequisites complete |
| 2026-12-19 | [PR #20](https://github.com/ysujith728/orbit-edge-x/pull/20), review fix `dfd8ad1`, merged `c229add` | 21 CORE-01 tests, 57 full-suite tests and 3 unittest checks passed. [Python 3.11/3.13 CI](https://github.com/ysujith728/orbit-edge-x/actions/runs/50516496895) passed. Owner-authorized review and merge; issue #2 closed | INT-01/INT-02 await their other prerequisite cores |

## Reproduction and observations

Use `main` at or after merged commit `c229add`. Run `python -m pytest -q tests/cluster` and `python -m orbit_edge.cluster demo`. The standalone fake-clock fixture registered 3 nodes and 3 cameras, with active/suspected/offline states at six simulated seconds and revision 10. Loopback HTTP verified authenticated enrollment, status transitions, stale/duplicate heartbeat rejection and graceful removal. Persisted worker identity survived concurrent initialization and restart. Review fixes cover reusable membership capacity, bounded retired credentials, idempotent removal, origin identity normalization, offline draining, opaque IDs and strict request framing. Real multi-device LAN integration belongs to INT-01; replicated Head state and TLS deployment remain later work.
