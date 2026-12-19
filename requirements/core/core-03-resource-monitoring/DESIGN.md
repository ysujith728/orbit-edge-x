# CORE-03 — Design

Implementation location: `orbit_edge/monitoring/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Injected sample provider or psutil/OS measurement; fake workload metrics |
| Output | Telemetry envelope, profile throughput/latency table |
| Consumer | C03 fixture -> INT-01, INT-02 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Sample CPU and RAM every two seconds, track queue/inference timing and optional RTT, GPU or battery. Detect absent signals and label null. Include sequence and UTC time. Profile by model/provider with fixed warm-up/run.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
