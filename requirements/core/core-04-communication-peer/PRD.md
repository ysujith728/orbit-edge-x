# CORE-04 — HTTP transport, optional NanoMQ adapter and peer execution interface

Owner **Harshith** · reviewer Bhavith · due 2026-12-27 · SORs SOR-09, SOR-16

**Review 1** · [Milestone M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) · [Issue #5](https://github.com/ysujith728/orbit-edge-x/issues/5) · Accepted

## Outcome

HTTP transport, optional NanoMQ adapter and peer execution interface. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Mock receiver, event and PeerTask fixtures.
- Output: Acknowledgement, correlated TaskResult and link timing.
- Scope: Implement transport interface send_event and submit_task. Use HTTP adapter first; optional NanoMQ publishes metadata QoS 1. Bound payload size, deadline and retries, validate task IDs/attempts/epochs, reject unsupported capability. Inject timeouts.
- Downstream: C04 fixture -> INT-01, INT-04.

**Example.** Laptop A sends one record twice because the reply was lost. The Head keeps one copy and answers "duplicate".

**LF Edge.** The NanoMQ path now works with a real broker (PR #51). The live system still sends records by HTTP until the two-laptop comparison is done.

## Acceptance

Loopback two processes, token rejection, duplicate event, task timeout, mismatched correlation ID, payload limit; record NanoMQ evaluation separately.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
