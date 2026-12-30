# INT-05 — Quorum leadership + offline local workers + dashboard recovery

Owner **Sujith** · reviewer Harshith · due 2027-02-03 · SORs SOR-10,11,12,13,15

**After Review 1** · [Milestone M07](https://github.com/ysujith728/orbit-edge-x/milestone/7) · [Issue #18](https://github.com/ysujith728/orbit-edge-x/issues/18) · Planned

Prerequisites: C08 + C12 + C01 + C09 + INT-04. Start fixtures immediately, connect actual modules after component acceptance. Integrate durable events, authority store, membership and UI; demonstrate controlled worker/head outage, safe degraded operation, resnapshot. Harshith reviews epoch semantics.

Acceptance: Kill leader, verify majority election and stale command rejection. Lose majority, verify freeze and local events; restore and replay, ensure duplicate count and cleanup.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
