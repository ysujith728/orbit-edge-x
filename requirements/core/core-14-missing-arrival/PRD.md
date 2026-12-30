# CORE-14 — Missing arrival alert

Owner **Sujith** · suggested reviewer Bhavith · due 2027-01-04 · SORs SOR-19

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #43](https://github.com/ysujith728/orbit-edge-x/issues/43) · Merged. Labelled walks pending

## Outcome

The system notices when someone who left one camera does not reach the next one in time.

**Example.** A person leaves phone 1 towards the stairs at 10:42:04. Phone 2 normally sees them within 8 s. Nobody appears, so at 10:42:16 the operator is asked to check the stairs.

- Input: `HandoverHint` from CORE-05 and `TrackEvent` from CORE-06.
- Output: `Arrival` with status pending, arrived, missing, arrived_late or unverifiable.
- Used by: CORE-09 alerts, INT-01.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
