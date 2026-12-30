# INT-02 — Live resource and scheduling view

Owner **Vignesh** · reviewer Sujith · due 2027-01-04 · SORs SOR-01,02,03,12

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #15](https://github.com/ysujith728/orbit-edge-x/issues/15) · Accepted

**Why it moved.** It was planned for 20 January. INT-01 uses its server and data format, so it was merged on 30 December (PR #36). The two-laptop check passed on 21 December.

**Example.** Laptop A has six pictures waiting and laptop B has none, so B is chosen. When B is stopped, the next task goes to A.

Prerequisites: C01 + C03 + C07 + C09. Start fixtures immediately, connect actual modules after component acceptance. Wire registry snapshots and telemetry into scheduler, publish reasons to dashboard, update on join/drain and handle stale candidates.

Acceptance: Add second worker, pressure first, see eligible decision and rejection reasons; drop heartbeat, verify stale state and exclusion; reconnect UI.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
