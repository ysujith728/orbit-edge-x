# INT-04 — Camera rescue: another laptop takes over

Owner **Harshith** · reviewer Vignesh · due 2027-01-27 · SORs SOR-03, SOR-07, SOR-08, SOR-09, SOR-10, SOR-15

**After Review 1** · [Milestone M06](https://github.com/ysujith728/orbit-edge-x/milestone/6) · [Issue #17](https://github.com/ysujith728/orbit-edge-x/issues/17) · Planned

## The problem

When a laptop stops, its phones keep streaming but nobody analyses them. The rehearsal (CORE-16) says where they *would* go. This step moves them for real.

## Example

The power cable of laptop A is pulled. After 6 seconds the Head marks it offline and asks laptop B to open phone 1. About 10 seconds later the map shows phone 1 working again, now read by laptop B.

## What already exists

- Phone streams that any laptop can open (CORE-13).
- Rehearsal with reasons (CORE-16).
- Scheduler with reservations and epochs (CORE-07).
- Peer task interface (CORE-04).

## What to build

- A camera list on the Head with the stream address, sent only to the laptop that needs it.
- Take-over and hand-back commands with an epoch, so that two laptops never read one camera as owners.
- A **second opinion** task: a small cropped picture goes to a stronger laptop when detection is unsure.

**Not included:** Moving a running program or its memory between laptops.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| I04-T01 | Unplug a laptop with one phone | Phone analysed again within 15 s, 5 trials |
| I04-T02 | Compare with the rehearsal | Same laptop chosen, or the difference is explained |
| I04-T03 | The old laptop returns | Never two owners of one camera |
| I04-T04 | No laptop has room | Clear message, and no overload |
| I04-T05 | Built-in webcam | Reported as lost |
| I04-T06 | Second opinion times out | The first result is kept, and nothing waits |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 20 to 22 January | Commands and epochs on one computer. Sujith prepares the worker side from 17 January |
| 23 to 25 January | Real take-over with phones |
| 26 to 27 January | 5 trials and second opinion |

## Risks

| Risk | What we do |
|---|---|
| Stream addresses contain passwords | Send them only over CORE-19 connections and never show them |
| Moving back and forth | Wait 30 seconds before handing back |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
