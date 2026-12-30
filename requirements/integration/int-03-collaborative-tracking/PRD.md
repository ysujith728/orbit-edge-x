# INT-03 — Reliable alerts with several people

Owner **Bhavith** · reviewer Sujith · due 2027-01-22 · SORs SOR-04, SOR-05, SOR-06, SOR-07, SOR-19

**After Review 1** · [Milestone M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) · [Issue #16](https://github.com/ysujith728/orbit-edge-x/issues/16) · Planned

## The problem

Review 1 is demonstrated with one or two walkers. A real site has groups, so matching must work inside the live system and not only on test data.

## Example

Four people walk from phone 1 to phone 2. One stops half way. The dashboard names the clothing colour of the person who did not arrive, and the other three raise no alert.

## What already exists

- Detection, tracking, prediction and alerts running together (INT-01).
- Operator reviews and scoring (CORE-18).

## What to build

- CORE-10 connected to the live Head.
- Clothing colour in the alert, for example "person in a red top".
- A labelled group trial and its score.

**Not included:** Large crowds where people are mostly hidden.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| I03-T01 | 4 people, one stops | One alert, for the right person |
| I03-T02 | Two people swap order | No alert |
| I03-T03 | Phone 2 restarts during the walk | "Could not be checked" |
| I03-T04 | 40 labelled group walks | At least 85% of alerts right and 80% of problems caught, with counts |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 17 to 18 January | Connect CORE-10 |
| 19 to 20 January | Alert text and tests |
| 21 to 22 January | 40 group walks |

## Risks

| Risk | What we do |
|---|---|
| Scores below target | Report them honestly, keep the "not sure" rule and list the causes |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
