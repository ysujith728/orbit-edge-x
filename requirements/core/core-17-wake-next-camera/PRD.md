# CORE-17 — Wake the next camera before someone arrives

Owner **Sujith** · suggested reviewer Vignesh · due 2027-01-04 · SORs SOR-22

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #58](https://github.com/ysujith728/orbit-edge-x/issues/58) · Merged. Physical check pending

## Outcome

Quiet cameras are analysed slowly to save power. When the Head predicts an arrival, the next camera speeds up before the person gets there.

**Example.** Phone 2 watches an empty corridor at 2 pictures per second. Someone leaves phone 1, so phone 2 changes to 5 pictures per second about 2 seconds before they appear.

- Input: Detections on this laptop, and the wake list from the Head.
- Output: A state (idle, active, waking, on guard or steady) and pictures per second.
- Used by: INT-01 worker, CORE-09.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
