# CORE-10 — Match the same person across cameras

Owner **Bhavith** · reviewer Sujith · due 2027-01-16 · SORs SOR-06

**After Review 1** · [Milestone M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) · [Issue #11](https://github.com/ysujith728/orbit-edge-x/issues/11) · Planned

## The problem

The missing arrival alert only knows that *a* person arrived. If Asha stops on the stairs and Ravi walks up, Ravi counts as the arrival and Asha is forgotten. This is the biggest weakness of the project.

## Example

Asha (red top) and Ravi (blue top) leave phone 1 within three seconds. Only Ravi reaches phone 2. The system matches Ravi, keeps waiting for Asha, and then alerts for her.

## What already exists

- Short track IDs and boxes from CORE-06.
- Expected arrivals and time limits from CORE-14.
- Colour names from CORE-15.

## What to build

- A **description** of each track: colours of the upper and lower clothing, and body shape, averaged over its clearest pictures. No face data.
- A **score** from 0 to 1 that combines description, travel time and direction.
- A **decision**: same person, different person, or not sure. "Not sure" never cancels a wait.
- A temporary journey ID that is deleted 10 minutes after the last sighting.

**Not included:** Face recognition, knowing who someone is, and keeping descriptions after the event.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| C10-T01 | One person walks from A to B | Matched |
| C10-T02 | Two people leave, one arrives | Correct one matched, alert for the other |
| C10-T03 | Two people in similar clothes | "Not sure", and nobody is cancelled |
| C10-T04 | Lighting differs between cameras | Result recorded, with an example picture description |
| C10-T05 | Late or repeated records | Same result, no double match |
| C10-T06 | 30 labelled journeys by at least 4 consenting people | Precision at least 90%, recall at least 70%, reported with counts |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 8 to 10 January | Description and score on recorded clips |
| 11 to 13 January | Assignment, "not sure" rule and tests |
| 14 to 16 January | 30 labelled journeys and the result table |

## Risks

| Risk | What we do |
|---|---|
| Phones show colours differently | Compare colour names first and correct brightness per camera |
| Uniforms or similar clothes | "Not sure" keeps the safer behaviour |
| A heavy matching model is too slow | Start with colour. Try a small model only if recall stays below 70% |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
