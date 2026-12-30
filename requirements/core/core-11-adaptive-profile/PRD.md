# CORE-11 — Adaptive quality and benchmark instrumentation

Owner **Vignesh** · reviewer Bhavith · due 2027-01-16 · SORs SOR-08, SOR-14

**After Review 1** · [Milestone M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) · [Issue #12](https://github.com/ysujith728/orbit-edge-x/issues/12) · In review, PR #35

## Outcome

Adaptive quality and benchmark instrumentation. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Fixture resource pressure, latency/queue and calibrated profile table.
- Output: ProfilePolicy, reasons and metrics run record.
- Scope: Choose allowed high/medium/low profiles with a minimum quality threshold. Implement consecutive threshold crossings, hysteresis, safe cooldown and restore. Produce run manifest and counters for static vs adaptive comparisons. Bhavith supplies detector profile measurements.
- Downstream: C11 fixture -> INT-04, INT-06.

**Example.** A quiet camera runs at low quality. When CORE-05 predicts someone will arrive, its quality rises before they do. This uses predictions already produced by the live system.

## Acceptance

Test overload transition, lower bound, stable workload (no thrash), recovery, invalid profile table, missing telemetry; compare fixture decisions and later actual quality.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
