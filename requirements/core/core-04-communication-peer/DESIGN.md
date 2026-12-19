# CORE-04 — Design

Implementation location: `orbit_edge/transport/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Mock receiver, event and PeerTask fixtures |
| Output | Acknowledgement, correlated TaskResult and link timing |
| Consumer | C04 fixture -> INT-01, INT-04 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Implement transport interface send_event and submit_task. Use HTTP adapter first; optional NanoMQ publishes metadata QoS 1. Bound payload size, deadline and retries, validate task IDs/attempts/epochs, reject unsupported capability. Inject timeouts.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
