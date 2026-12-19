# INT-02 — Live resource and scheduling view

Owner **Vignesh** · reviewer Sujith · due 2027-01-20 · SORs SOR-01,02,03,12

Prerequisites: C01 + C03 + C07 + C09. Start fixtures immediately, connect actual modules after component acceptance. Wire registry snapshots and telemetry into scheduler, publish reasons to dashboard, update on join/drain and handle stale candidates.

Acceptance: Add second worker, pressure first, see eligible decision and rejection reasons; drop heartbeat, verify stale state and exclusion; reconnect UI.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
