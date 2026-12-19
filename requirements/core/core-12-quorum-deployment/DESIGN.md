# CORE-12 — Design

Implementation location: `orbit_edge/reliability/leadership/ and deployment/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Three-voter sandbox/etcd test cluster, fake worker and assignment fixtures |
| Output | Leader lease, epoch, persisted authoritative assignments, deploy/health scripts |
| Consumer | C12 fixture -> INT-05 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Use existing consensus implementation, validate lease with atomic compare-and-swap; persist assignment with revision-based fence. Reject stale epoch at worker and stop new global assignments without quorum. Provide Compose for compatible services, native camera setup and bounded fault controls.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
