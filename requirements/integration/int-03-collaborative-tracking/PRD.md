# INT-03 — Local detection→tracking→identity→handover chain

Owner **Bhavith** · reviewer Sujith · due 2027-01-22 · SORs SOR-04,05,06,07

Prerequisites: C02 + C06 + C10 + C05. Start fixtures immediately, connect actual modules after component acceptance. Connect capture and tracker, send compact track events to association, calculate topology hint. Compare actual controlled A→B journey to annotation.

Acceptance: Pass known route, ambiguous object and expired hint; measure association precision/recall and ID switches, record failure observations.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
