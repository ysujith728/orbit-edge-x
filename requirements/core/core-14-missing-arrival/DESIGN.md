# CORE-14 — Design

Implementation location: `orbit_edge/arrival/`. It runs and is tested without the other modules.

| Boundary | Design |
|---|---|
| Input | `HandoverHint` from CORE-05 and `TrackEvent` from CORE-06 |
| Output | `Arrival` with status pending, arrived, missing, arrived_late or unverifiable |
| Consumer | CORE-09 alerts, INT-01 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |
