# INT-05 — Survive any single failure

Owner **Sujith** · reviewer Harshith · due 2027-02-03 · SORs SOR-10, SOR-11, SOR-12, SOR-13, SOR-15

**After Review 1** · [Milestone M07](https://github.com/ysujith728/orbit-edge-x/milestone/7) · [Issue #18](https://github.com/ysujith728/orbit-edge-x/issues/18) · Planned

## The problem

Each protection is built and tested alone. The promise to an organiser is simpler: whatever single thing breaks, the site is watched again without help.

## Example

During a walk, the laptop that runs both the Head and a camera is switched off. A new Head is chosen, its camera moves, saved records arrive, and the operator loses no alert.

## What already exists

- Outbox and automatic rejoin.
- Election (CORE-12).
- Camera rescue (INT-04).
- Secure connections (CORE-19).

## What to build

- One start-up order that joins them.
- Waiting arrivals saved outside the Head, so that they survive a change of Head.
- A failure script that breaks one thing at a time and records the times.
- A dashboard that finds the new Head by itself.

**Not included:** Two unrelated failures at the same moment.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| I05-T01 | Worker, Head, phone, Wi-Fi and Head with worker, one at a time | Watched again within 30 s, or a clear message says why not |
| I05-T02 | Records after each failure | None lost and none counted twice |
| I05-T03 | An arrival that was pending | Still completed or alerted |
| I05-T04 | Two of three laptops lost | Remaining laptop keeps analysing and says that coordination has stopped |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 28 to 29 January | Join the parts |
| 30 January to 1 February | Failure script and fixes |
| 2 to 3 February | 5 measured rounds |

## Risks

| Risk | What we do |
|---|---|
| Failures interact in surprising ways | Test pairs only after every single failure passes |
| Late CORE-12 or INT-04 | Test the ready parts first and report the rest as pending |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
