# CORE-16 — What-if failure rehearsal

Owner **Sujith** · suggested reviewer Vignesh · due 2027-01-04 · SORs SOR-21

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #45](https://github.com/ysujith728/orbit-edge-x/issues/45) · Accepted

## Outcome

The operator can test the loss of a laptop on paper before it happens.

**Example.** Laptop A reads phone 1 and its own webcam. The rehearsal says phone 1 would move to laptop B, and the webcam would be lost.

- Input: Current laptops, their measurements and their cameras.
- Output: For each camera: where it would go, or why it would be lost.
- Used by: CORE-09 button, INT-01, later INT-04.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
