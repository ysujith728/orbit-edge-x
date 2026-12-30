# CORE-18 — Design

Implementation location: `orbit_edge/incidents/` and `orbit_edge/live/report.py`. It runs and is tested without the other modules.

| Boundary | Design |
|---|---|
| Input | Alerts from CORE-14, operator reviews, and cases the system missed |
| Output | Saved alerts, a score, and a report as JSON and as a readable document |
| Consumer | CORE-09 Results page, INT-01, later CORE-20, INT-03 and INT-06 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |
