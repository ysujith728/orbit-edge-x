# CORE-11 — Adjust picture quality under pressure

Owner **Vignesh** · reviewer Bhavith · due 2027-01-16 · SORs SOR-08, SOR-14

**After Review 1** · [Milestone M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) · [Issue #12](https://github.com/ysujith728/orbit-edge-x/issues/12) · In review, PR #35

## The problem

CORE-17 already changes *how often* pictures are analysed. When a laptop is still overloaded, the remaining choice is *how large* each picture is. Smaller pictures are faster but miss small or distant people.

## Example

Laptop A reaches 90% CPU for 6 seconds. Its quiet camera drops from 640 to 480 pixels, and the busy camera stays at 640. When CPU falls below 55% for a while, quality returns.

## What already exists

- Quality rules with waiting times in PR #35.
- Pace per camera from CORE-17.
- CPU history and forecast from the live Head.

## What to build

- Measured profiles: time and accuracy for 320, 480 and 640 pixels on each laptop.
- The connection from the policy to the live worker.
- A rule for who gives way first: idle cameras, then active ones, and never a camera waiting for an arrival.

**Not included:** Changing the detection model while running.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| C11-T01 | CPU jumps for one reading | No change |
| C11-T02 | Overload continues | One step down, with a reason on the System page |
| C11-T03 | A camera is waiting for an arrival | Its quality is never lowered |
| C11-T04 | Load goes up and down around the limit | No more than one change in 10 seconds |
| C11-T05 | Same clip at fixed and adaptive quality | Delay, CPU and recall reported together, even if the result is worse |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 8 to 9 January | Update PR #35 to current main and measure profiles |
| 10 to 13 January | Connect to the worker and the System page |
| 14 to 16 January | Fixed against adaptive comparison |

## Risks

| Risk | What we do |
|---|---|
| Quality drops hide people | Minimum accuracy, and full quality for expected arrivals |
| Conflict with CORE-17 | CORE-17 owns pictures per second and CORE-11 owns picture size |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
