# INT-04 — Actual eligible peer task and adaptive fallback

Owner **Harshith** · reviewer Vignesh · due 2027-01-27 · SORs SOR-03,07,08,09,10,15

Prerequisites: C04 + C07 + C05 + C11 + C02 + C08 (+ INT-03 hints). Start fixtures immediately, connect actual modules after component acceptance. Wire scheduler decision to peer executor and profile policy, return task result only for current attempt and epoch. Persist emitted outcomes; local fallback if remote cost or timeout exceeds benefit.

Acceptance: Apply bounded load, offload real selected task, record payload/latency/reason, disconnect peer and prove local fallback + replay; verify timeout/duplicate result handling.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
