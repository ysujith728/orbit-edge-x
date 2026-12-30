# INT-04 — Actual eligible peer task and adaptive fallback

Owner **Harshith** · reviewer Vignesh · due 2027-01-27 · SORs SOR-03,07,08,09,10,15

**After Review 1** · [Milestone M06](https://github.com/ysujith728/orbit-edge-x/milestone/6) · [Issue #17](https://github.com/ysujith728/orbit-edge-x/issues/17) · Planned

**What already exists.** Phone streams that any laptop can open (CORE-13) and a failure rehearsal (CORE-16). This step moves a camera for real.

**Example.** Laptop A is unplugged. Laptop B opens phone 1 and analysis continues.

Prerequisites: C04 + C07 + C05 + C11 + C02 + C08 + C13 + C16 (+ INT-03 hints). Start fixtures immediately, connect actual modules after component acceptance. Wire scheduler decision to peer executor and profile policy, return task result only for current attempt and epoch. Persist emitted outcomes; local fallback if remote cost or timeout exceeds benefit.

Acceptance: Unplug a laptop, move its phone stream to another laptop, and compare the result with the CORE-16 rehearsal. Apply bounded load, offload real selected task, record payload/latency/reason, disconnect peer and prove local fallback + replay; verify timeout/duplicate result handling.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
