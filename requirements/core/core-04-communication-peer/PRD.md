# CORE-04 — HTTP transport, optional NanoMQ adapter and peer execution interface

Owner **Harshith** · reviewer Bhavith · due 2026-12-27 · SORs SOR-09, SOR-16

## Outcome

HTTP transport, optional NanoMQ adapter and peer execution interface. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Mock receiver, event and PeerTask fixtures.
- Output: Acknowledgement, correlated TaskResult and link timing.
- Scope: Implement transport interface send_event and submit_task. Use HTTP adapter first; optional NanoMQ publishes metadata QoS 1. Bound payload size, deadline and retries, validate task IDs/attempts/epochs, reject unsupported capability. Inject timeouts.
- Downstream: C04 fixture -> INT-01, INT-04.

## Acceptance

Loopback two processes, token rejection, duplicate event, task timeout, mismatched correlation ID, payload limit; record NanoMQ evaluation separately.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
