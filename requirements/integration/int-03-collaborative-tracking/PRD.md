# INT-03 — Local detection→tracking→identity→handover chain

Owner **Bhavith** · reviewer Sujith · due 2027-01-22 · SORs SOR-04,05,06,07

**After Review 1** · [Milestone M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) · [Issue #16](https://github.com/ysujith728/orbit-edge-x/issues/16) · Planned

**What already runs.** Detection, tracking, next-camera prediction and the missing arrival alert run together in INT-01. This step adds matching the same person across cameras.

**Example.** Two people leave phone 1 and only one reaches phone 2. The alert names the right one.

Prerequisites: C02 + C06 + C10 + C05 + C14. Start fixtures immediately, connect actual modules after component acceptance. Connect capture and tracker, send compact track events to association, calculate topology hint. Compare actual controlled A→B journey to annotation.

Acceptance: With two people walking together, alert for the one who did not arrive. Pass known route, ambiguous object and expired hint; measure association precision/recall and ID switches, record failure observations.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
