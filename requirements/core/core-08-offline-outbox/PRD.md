# CORE-08 — Durable event storage and replay

Owner **Harshith** · reviewer Sujith · due 2027-01-02 · SORs SOR-10

**Review 1** · [Milestone M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) · [Issue #9](https://github.com/ysujith728/orbit-edge-x/issues/9) · Accepted

## Outcome

Durable event storage and replay. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Track/detection fixtures, injected fake sender and acknowledgements.
- Output: Persistent pending events, retry/dead-letter counts.
- Scope: Use SQLite transactional insertion by event_id, bounded storage, retry with capped exponential delay and jitter, delete only on valid ack. Reopen database and resume. Receiver fixture uses unique event IDs.
- Downstream: C08 fixture -> INT-04, INT-05.

## Acceptance

Test disconnected insert, restart, duplicate ack, timeout, partial replay, invalid ack and cap exhaustion; verify exact unique accepted events on recovery.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
