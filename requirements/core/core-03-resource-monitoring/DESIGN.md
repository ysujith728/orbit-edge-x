# CORE-03 — Design

Implementation location: `src/resource_management/` and `shared/telemetry.py`. Extend Vignesh's existing sampler and scoring implementation. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Injected sample provider or psutil/OS measurement; fake workload metrics |
| Output | Telemetry envelope, profile throughput/latency table |
| Consumer | C03 fixture -> INT-01, INT-02 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Sample CPU and RAM every two seconds, track queue/inference timing and optional RTT, GPU or battery. Detect absent signals and label null. Include sequence and UTC time. Profile by model/provider with fixed warm-up/run.

The existing sampler reports CPU/memory utilization, available RAM in decimal MB, disk bytes, logical cores and normalized resource score. Extend with application queue and timing measurements through the shared contract and reuse the existing headroom score. Convert decimal MB to bytes at the scheduler adapter and retain UTC timestamp and unique event ID. Existing typed telemetry tests must continue passing.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
