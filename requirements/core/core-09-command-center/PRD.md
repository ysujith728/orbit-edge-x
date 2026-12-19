# CORE-09 — Dynamic topology and event-driven operations UI

Owner **Sujith** · reviewer Vignesh · due 2027-01-16 · SORs SOR-12

## Outcome

Dynamic topology and event-driven operations UI. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Fixture snapshot/delta stream or API adapter.
- Output: Browser overview, node details, decision/recovery timeline.
- Scope: Use React + TypeScript after fixtures agree. Show live vs fixture modes, actual timestamps, stale/offline states, dynamic camera grid and topology. Connect snapshot then ordered deltas; reconnect on gap. Add experiment views after basic flow.
- Downstream: C09 fixture -> INT-02, INT-05.

## Acceptance

Test 1–5 nodes, reconnect/gap, missing GPU, stale event, no leader, and responsive screen. Fixture view clearly labeled; actual LAN validation INT-02.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
