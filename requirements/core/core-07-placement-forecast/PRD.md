# CORE-07 — Forecast and explainable placement

Owner **Vignesh** · reviewer Harshith · due 2027-01-02 · SORs SOR-03

## Outcome

Forecast and explainable placement. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Synthetic worker capacity/telemetry history, task and handover hint fixtures.
- Output: PlacementDecision and candidate rejection reasons.
- Scope: Implement hard feasibility filter, EWMA/trend forecast, weighted normalized completion/pressure/cost score, baseline static/reactive, tie-break and reservation interface. Apply cooldown and minimum benefit. No network dependency.
- Downstream: C07 fixture -> INT-02, INT-04.

## Acceptance

Test stale telemetry, no feasible node, incompatible provider, capacity limit, tie, simulated impending overload and hint expiry; compare predicted decisions to baseline.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
