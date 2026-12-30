# CORE-09 — Command Center

Owner **Sujith** · reviewer Vignesh · due 2027-01-04 · SORs SOR-12, SOR-19, SOR-20, SOR-21, SOR-22, SOR-23

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #10](https://github.com/ysujith728/orbit-edge-x/issues/10) · Accepted

## Outcome

Dynamic topology and event-driven operations UI. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Fixture snapshot/delta stream or API adapter.
- Output: three pages.

| Page | Question it answers |
|---|---|
| Watch | Is anyone missing, and where should I look? |
| System | Are the phones and laptops working, and which one is busy? |
| Results | Can I trust the alerts, and how well does the edge work? |

[Follow-up #73](https://github.com/ysujith728/orbit-edge-x/issues/73) adds a route coverage summary and direct worker inspection to Watch. Results compares recorded payloads with a user-adjustable video model. This uses existing v1 fields and makes no changes to cameras or placement.

- Scope: Use React + TypeScript after fixtures agree. Show live vs fixture modes, actual timestamps, stale/offline states, dynamic camera grid and topology. Connect snapshot then ordered deltas; reconnect on gap. Add experiment views after basic flow.
- Downstream: C09 fixture -> INT-01, INT-02, INT-05.

**Example.** Phone 2 loses Wi-Fi. Its line turns amber and reads "Reconnecting" while phone 1 stays green.

**Design rules.** One sentence at the top says what to do. Violet always means "predicted", red means "check now" and teal means "working". Every colour also has words. It works on a phone, on a projector and in light or dark.

**Why it moved.** It was planned for 16 January. Review 1 now shows the live map, so it was merged on 30 December (PR #34 and PR #52).

## Acceptance

Show cameras, laptops and the Head with the state of each link. Show an expected arrival, an alert, a search answer and a failure rehearsal. Missing measurements read "unavailable" and never zero. Test 1–5 nodes, reconnect/gap, missing GPU, stale event, no leader, and responsive screen. Fixture view clearly labeled; actual LAN validation INT-02.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
