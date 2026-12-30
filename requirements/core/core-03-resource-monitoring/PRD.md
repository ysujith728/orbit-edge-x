# CORE-03 — Real resource sample collection and capability profiling

Owner **Vignesh** · reviewer Sujith · due 2026-12-24 · SORs SOR-02

**Review 1** · [Milestone M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) · [Issue #4](https://github.com/ysujith728/orbit-edge-x/issues/4) · Accepted

## Outcome

Existing foundation: [PR #1](https://github.com/ysujith728/orbit-edge-x/pull/1) delivers the standalone sampling, task/telemetry schemas and scoring. Extend that code with periodic application-level metrics, profiling and integration adapters; review existing tests before changing the contracts.

Real resource sample collection and capability profiling. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Injected sample provider or psutil/OS measurement; fake workload metrics.
- Output: Telemetry envelope, profile throughput/latency table.
- Scope: Sample CPU and RAM every two seconds, track queue/inference timing and optional RTT, GPU or battery. Detect absent signals and label null. Include sequence and UTC time. Profile by model/provider with fixed warm-up/run.
- Downstream: C03 fixture -> INT-01, INT-02.

## Acceptance

Test simulated load, missing sensor, staleness, invalid range, clock behavior, and real device sampling.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
