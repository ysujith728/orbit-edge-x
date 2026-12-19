# CORE-08 — Design

Implementation location: `orbit_edge/reliability/outbox/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Track/detection fixtures, injected fake sender and acknowledgements |
| Output | Persistent pending events, retry/dead-letter counts |
| Consumer | C08 fixture -> INT-04, INT-05 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Use SQLite transactional insertion by event_id, bounded storage, retry with capped exponential delay and jitter, delete only on valid ack. Reopen database and resume. Receiver fixture uses unique event IDs.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
