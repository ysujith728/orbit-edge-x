# CORE-10 — Design

Implementation location: `orbit_edge/analytics/association/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Stored TrackEvent fixtures, camera adjacency and arrival windows |
| Output | GlobalTrack ID, association confidence and journey events |
| Consumer | C10 fixture -> INT-03 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Restrict matching to topology/time candidates, compare label/appearance and temporal consistency, reject ambiguous matches; maintain TTL maps and provisional IDs. Start with controlled object markers or reproducible appearance descriptors; evaluate before adding heavier ReID.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
