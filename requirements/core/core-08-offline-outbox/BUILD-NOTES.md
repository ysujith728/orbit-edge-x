# CORE-08 — Build notes

Status: Implemented (fixture-verified; peer review skipped per request) · owner Harshith · peer reviewer Sujith

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-27 | base `cdc7a8b` (uncommitted) | Python 3.14.10; `.venv/bin/python -m pytest -q tests/reliability` → `21 passed in 0.50s` (covers C08-T01, C08-T02, C08-T03); `.venv/bin/python -m orbit_edge.reliability.outbox` → deterministic JSON output confirming exact unique accepted IDs (`00000000-0000-0000-0000-000000000001`, `00000000-0000-0000-0000-000000000002`), dead-letter exhaustion (`00000000-0000-0000-0000-000000000003`), duplicate suppression (`1`), invalid ack rejection (`1`). | Integration with real transport/Head receiver pending in INT-04/INT-05. |
