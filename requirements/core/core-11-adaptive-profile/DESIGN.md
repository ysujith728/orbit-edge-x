# CORE-11 — Design

Implementation location: `orbit_edge/policy/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Fixture resource pressure, latency/queue and calibrated profile table |
| Output | ProfilePolicy, reasons and metrics run record |
| Consumer | C11 fixture -> INT-04, INT-06 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Choose allowed high/medium/low profiles with a minimum quality threshold. Implement consecutive threshold crossings, hysteresis, safe cooldown and restore. Produce run manifest and counters for static vs adaptive comparisons. Bhavith supplies detector profile measurements.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
