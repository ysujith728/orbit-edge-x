# INT-05 — Quorum leadership + offline local workers + dashboard recovery

Owner **Sujith** · reviewer Harshith · due 2027-02-03 · SORs SOR-10,11,12,13,15

Prerequisites: C08 + C12 + C01 + C09 + INT-04. Start fixtures immediately, connect actual modules after component acceptance. Integrate durable events, authority store, membership and UI; demonstrate controlled worker/head outage, safe degraded operation, resnapshot. Harshith reviews epoch semantics.

Acceptance: Kill leader, verify majority election and stale command rejection. Lose majority, verify freeze and local events; restore and replay, ensure duplicate count and cleanup.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
