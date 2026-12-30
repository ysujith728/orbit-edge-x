# CORE-12 — Replicated Head authority and repeatable deployment

Owner **Harshith** · reviewer Sujith · due 2027-01-23 · SORs SOR-11, SOR-13

**After Review 1** · [Milestone M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) · [Issue #13](https://github.com/ysujith728/orbit-edge-x/issues/13) · Planned

## Outcome

Replicated Head authority and repeatable deployment. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Three-voter sandbox/etcd test cluster, fake worker and assignment fixtures.
- Output: Leader lease, epoch, persisted authoritative assignments, deploy/health scripts.
- Scope: Use existing consensus implementation, validate lease with atomic compare-and-swap; persist assignment with revision-based fence. Reject stale epoch at worker and stop new global assignments without quorum. Provide Compose for compatible services, native camera setup and bounded fault controls.
- Downstream: C12 fixture -> INT-05.

**Why it matters.** The live system has one fixed Head. While it is down, laptops keep analysing but alerts pause.

**Example.** Laptop A runs the Head and is switched off. Laptops B and C agree that B becomes the Head, and alerts continue.

## Acceptance

Test majority failover, minority partition, stale former Head, concurrent assignment, restart persistence, failed lease and restoration. Label local simulated voters separately from physical devices.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
