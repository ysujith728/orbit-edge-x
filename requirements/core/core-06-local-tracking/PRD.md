# CORE-06 — Local tracking with short-lived IDs

Owner **Bhavith** · reviewer Sujith · due 2027-01-02 · SORs SOR-05

## Outcome

Local tracking with short-lived IDs. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Fixture detections per frame with timestamps and optional labeled clip.
- Output: TrackEvent, track lifecycle and ID metrics.
- Scope: Start with IoU/centroid association and motion prediction; deterministic matching with thresholds. Maintain per-camera track state, age unmatched tracks, and emit track exits. Use stored fixture detections until C02 is integrated.
- Downstream: C06 fixture -> INT-03.

## Acceptance

Test moving object, two crossing objects, missed detection, stale/out-of-order frame, ID reset on source restart; measure ID switches on labeled fixture.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
