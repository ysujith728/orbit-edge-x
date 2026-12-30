# INT-06 — Final measurements and release

Owner **Vignesh** · reviewer Bhavith · due 2027-02-12 · SORs SOR-14, SOR-17

**After Review 1** · [Milestone M08](https://github.com/ysujith728/orbit-edge-x/milestone/8) · [Issue #19](https://github.com/ysujith728/orbit-edge-x/issues/19) · Draft, PR #30

## The problem

We claim that this design is better than simpler ones. The final report must show where that is true, where it is not, and by how much.

## Example

The same recorded walk runs four times: one central laptop, separate laptops, fixed sharing, and our system. One table compares delay, network use, CPU, alerts and recovery.

## What already exists

- Run reports with delay, CPU and alert scores (CORE-18).
- HTTP and NanoMQ comparison (CORE-04).
- CPU saving measurement for CORE-17.
- Model-based benchmark in PR #30, to be rerun.

## What to build

- One command that replays the same clips in each setup.
- A comparison with parts switched off: no prediction, no pacing, no rescue.
- Charts and tables made directly from saved results.
- A tagged release that installs on a clean laptop.

**Not included:** Comparisons with commercial products.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| I06-T01 | Four setups, 3 runs each | Complete table, or a stated reason for each gap |
| I06-T02 | Each part switched off | Its real contribution is shown, even if small |
| I06-T03 | 1, 2, 3 and 4 laptops | Scaling chart |
| I06-T04 | Clean laptop | Demo runs from the release notes alone |
| I06-T05 | Every SOR | Linked to evidence or marked as not met |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 4 to 6 February | Replay command and trial run |
| 7 to 9 February | All measurements |
| 10 to 12 February | Charts, report and release |

## Risks

| Risk | What we do |
|---|---|
| Results do not favour our system | Report them. An honest negative result is still a result |
| Different laptops | Use the same laptop for the same role in every setup |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
