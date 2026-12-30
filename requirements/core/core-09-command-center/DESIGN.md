# CORE-09 — Design

Implementation location: `dashboard/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Fixture snapshot/delta stream or API adapter |
| Output | Live map, node details, alerts, search, what-if and activity timeline |
| Consumer | INT-01, INT-02, INT-05 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Use React + TypeScript after fixtures agree. Show live vs fixture modes, actual timestamps, stale/offline states, dynamic camera grid and topology. Connect snapshot then ordered deltas; reconnect on gap. Add experiment views after basic flow.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
