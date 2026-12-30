# CORE-20 — Learn walking times between cameras

Owner **Vignesh** · reviewer Sujith · due 2027-01-23 · SORs SOR-25

**After Review 1** · [Milestone M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) · [Issue #61](https://github.com/ysujith728/orbit-edge-x/issues/61) · Planned

## The problem

Someone must measure every route with a stopwatch and type the times into a file. If the times are wrong, alerts come too early or too late. Crowds and stairs also change walking times during the day.

## Example

The file says 1 to 8 seconds from the gate to the stage. After 40 arrivals the system has seen that 95% take 4 to 13 seconds. It suggests 13 seconds, the operator accepts, and false alarms fall.

## What already exists

- Arrival times for every completed journey (CORE-14).
- False alarms marked by the operator (CORE-18).
- Route file with a site plan.

## What to build

- A store of travel times for each route.
- A suggested time limit, with the number of journeys behind it.
- A Results page section to accept or ignore a suggestion.

**Not included:** Discovering unknown routes, and changing limits without a person.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| C20-T01 | Fewer than 20 journeys | No suggestion |
| C20-T02 | Generated times with a known spread | Suggestion within 10% of the true 95th percentile |
| C20-T03 | A few people stop to talk | They do not stretch the limit without a warning |
| C20-T04 | Accept, then restore | Limits change and return |
| C20-T05 | Same labelled walks, before and after | False and missed alerts compared |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 17 to 19 January | Store and suggestion with generated journeys |
| 20 to 21 January | Accept and restore on the Results page |
| 22 to 23 January | Comparison on recorded walks |

## Risks

| Risk | What we do |
|---|---|
| Longer limits delay real alerts | Show the added delay next to every suggestion |
| Wrong matches teach wrong times | Use only confident matches after CORE-10 |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
