# CORE-01 — Design

Implementation location: `orbit_edge/cluster/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Registration JSON and injected clock |
| Output | Membership snapshot, node/camera directory and status events |
| Consumer | C01 fixture -> INT-01, INT-02 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Implement persistent IDs, authenticated enroll, capabilities and heartbeat state machine. Store by node ID, reject conflicting identities, update monotonic sequence, expire after three heartbeat misses, drain before removal.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
