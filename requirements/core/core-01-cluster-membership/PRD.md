# CORE-01 — Node registration and heartbeat registry

Owner **Sujith** · reviewer Harshith · due 2026-12-24 · SORs SOR-01

**Review 1** · [Milestone M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) · [Issue #2](https://github.com/ysujith728/orbit-edge-x/issues/2) · Accepted

## Outcome

Node registration and heartbeat registry. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Registration JSON and injected clock.
- Output: Membership snapshot, node/camera directory and status events.
- Scope: Implement persistent IDs, authenticated enroll, capabilities and heartbeat state machine. Store by node ID, reject conflicting identities, update monotonic sequence, expire after three heartbeat misses, drain before removal.
- Downstream: C01 fixture -> INT-01, INT-02.

## Acceptance

Use a fake clock and three independent registration fixtures. Test valid/invalid token, reconnect, duplicate identity, stale heartbeat, timeout and draining.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
