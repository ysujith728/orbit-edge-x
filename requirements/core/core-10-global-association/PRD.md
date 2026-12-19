# CORE-10 — Cross-camera ephemeral identity

Owner **Bhavith** · reviewer Sujith · due 2027-01-16 · SORs SOR-06

## Outcome

Cross-camera ephemeral identity. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Stored TrackEvent fixtures, camera adjacency and arrival windows.
- Output: GlobalTrack ID, association confidence and journey events.
- Scope: Restrict matching to topology/time candidates, compare label/appearance and temporal consistency, reject ambiguous matches; maintain TTL maps and provisional IDs. Start with controlled object markers or reproducible appearance descriptors; evaluate before adding heavier ReID.
- Downstream: C10 fixture -> INT-03.

## Acceptance

Test same object A→B, different object, ambiguous match, expired window, clock uncertainty, duplicate event and disconnected peer; report association precision/recall.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
