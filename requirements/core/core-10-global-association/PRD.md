# CORE-10 — Cross-camera ephemeral identity

Owner **Bhavith** · reviewer Sujith · due 2027-01-16 · SORs SOR-06

**After Review 1** · [Milestone M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) · [Issue #11](https://github.com/ysujith728/orbit-edge-x/issues/11) · Planned

## Outcome

Cross-camera ephemeral identity. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Stored TrackEvent fixtures, camera adjacency and arrival windows.
- Output: GlobalTrack ID, association confidence and journey events.
- Scope: Restrict matching to topology/time candidates, compare label/appearance and temporal consistency, reject ambiguous matches; maintain TTL maps and provisional IDs. Start with controlled object markers or reproducible appearance descriptors; evaluate before adding heavier ReID.
- Downstream: C10 fixture -> INT-03.

**Why it is next.** The missing arrival alert (CORE-14) only knows that *a* person arrived. In a crowd someone else can satisfy it, and a real problem is missed.

**Example.** A person in red leaves phone 1 and a person in blue reaches phone 2. With this core the blue person no longer cancels the wait for the red one. Track numbers stay temporary, and faces are not used.

## Acceptance

Test same object A→B, different object, ambiguous match, expired window, clock uncertainty, duplicate event and disconnected peer; report association precision/recall.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
