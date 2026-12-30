# CORE-07 — Forecast and explainable placement

Owner **Vignesh** · reviewer Harshith · due 2027-01-02 · SORs SOR-03

**Review 1** · [Milestone M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) · [Issue #8](https://github.com/ysujith728/orbit-edge-x/issues/8) · Accepted

## Outcome

Forecast and explainable placement. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Synthetic worker capacity/telemetry history, task and handover hint fixtures.
- Output: PlacementDecision and candidate rejection reasons.
- Scope: Implement hard feasibility filter, EWMA/trend forecast, weighted normalized completion/pressure/cost score, baseline static/reactive, tie-break and reservation interface. Apply cooldown and minimum benefit. No network dependency.
- Downstream: C07 fixture -> INT-02, INT-04.

**Example.** Laptop A goes 50%, 75%, 95% CPU. The forecast is 100%, so its 100 ms task is expected to take 200 ms and moves to idle laptop B.

**Behaviour since PR #46, predictive mode only.** Expected inference time stretches when the forecast passes 80%, up to twofold at 100%. A handover hint counts as one extra job on the next camera's laptop, to keep room there. Static and reactive modes are unchanged so they remain fair baselines.

## Acceptance

Test stale telemetry, no feasible node, incompatible provider, capacity limit, tie, simulated impending overload and hint expiry; compare predicted decisions to baseline.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
