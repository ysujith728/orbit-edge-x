# CORE-07 — Design

Implementation location: `orbit_edge/scheduler/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Synthetic worker capacity/telemetry history, task and handover hint fixtures |
| Output | PlacementDecision and candidate rejection reasons |
| Consumer | C07 fixture -> INT-02, INT-04 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Implement hard feasibility filter, EWMA/trend forecast, weighted normalized completion/pressure/cost score, baseline static/reactive, tie-break and reservation interface. Apply cooldown and minimum benefit. No network dependency.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
