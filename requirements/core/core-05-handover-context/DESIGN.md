# CORE-05 — Design

Implementation location: `orbit_edge/handover/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Static camera adjacency, synthetic TrackEvent sequence and labeled next camera |
| Output | Candidate camera, confidence, predicted arrival, expiry |
| Consumer | C05 fixture -> INT-03, INT-04 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Represent directed camera edges with transit-time ranges and configurable exit zones. On track exit, rank adjacent camera using direction, timing and historical transition frequencies. Expire hints and suppress duplicates. Feed scheduler with optional hint independent of model.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
