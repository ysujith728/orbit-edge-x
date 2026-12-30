# CORE-05 — Topology-based handover hints

Owner **Sujith** · reviewer Bhavith · due 2027-01-02 · SORs SOR-07

**Review 1** · [Milestone M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) · [Issue #6](https://github.com/ysujith728/orbit-edge-x/issues/6) · Accepted

## Outcome

Topology-based handover hints. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Static camera adjacency, synthetic TrackEvent sequence and labeled next camera.
- Output: Candidate camera, confidence, predicted arrival, expiry.
- Scope: Represent directed camera edges with transit-time ranges and configurable exit zones. On track exit, rank adjacent camera using direction, timing and historical transition frequencies. Expire hints and suppress duplicates. Feed scheduler with optional hint independent of model.
- Downstream: C05 fixture -> INT-03, INT-04.

## Acceptance

Test A→B crossing, no adjacent camera, ambiguous routes, expired and duplicate hints; evaluate top-1 on labeled route fixture.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
