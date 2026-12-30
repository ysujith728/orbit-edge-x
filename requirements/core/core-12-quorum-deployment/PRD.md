# CORE-12 — Choose a new Head automatically

Owner **Harshith** · reviewer Sujith · due 2027-01-19 · SORs SOR-11, SOR-13

**After Review 1** · [Milestone M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) · [Issue #13](https://github.com/ysujith728/orbit-edge-x/issues/13) · Planned

## The problem

The live system has one fixed Head. If its laptop stops, the others keep analysing and save their records, but nobody raises alerts until a person restarts it.

## Example

Laptop A runs the Head and its battery dies. Within 15 seconds laptops B and C agree that B is the new Head. Workers reconnect, saved records arrive, and the dashboard says that B is in charge.

## What already exists

- Head container with a health check.
- Workers that save records and rejoin by themselves (CORE-08, INT-01).
- `leader_epoch` and `assignment_epoch` fields in every decision.

## What to build

- An **etcd** group on three laptops. We use a proven tool and do not write our own voting.
- A Head lease of 10 seconds, renewed every 3 seconds.
- A term number that rises with each new Head. Workers refuse commands with an older number.
- A short list of Head addresses in each worker, so that it can find the new one.

**Not included:** Our own consensus algorithm, and k3s unless three Linux machines are available.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| C12-T01 | Stop the Head laptop | New Head within 15 s, 5 trials, time recorded |
| C12-T02 | The old Head returns | Its commands are refused and it becomes a candidate |
| C12-T03 | Only one voter is left | No Head, analysis continues, no records lost |
| C12-T04 | Two candidates start together | Exactly one Head |
| C12-T05 | Restart all laptops | Alerts and reviews are still there |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 8 to 11 January | Three etcd voters in Docker on one computer, lease and term tests |
| 12 to 15 January | Head start and stop, worker address list |
| 16 to 19 January | Three physical laptops, 5 measured trials |

## Risks

| Risk | What we do |
|---|---|
| etcd on Windows laptops | Run it in Docker and test early on all three machines |
| Two Heads at once | Lease, term number and refusal by workers |
| Alerts are stored on one laptop | Copy alerts and reviews to etcd, which are small |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
