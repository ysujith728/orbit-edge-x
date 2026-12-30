# CORE-04 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C04-T01 | Feed fixture (Mock receiver, event and PeerTask fixtures); verify acknowledgement, correlated taskresult and link timing matches the expected contract. |
| C04-T02 | Loopback two processes, token rejection, duplicate event, task timeout, mismatched correlation ID, payload limit; record NanoMQ evaluation separately. |
| C04-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |
| C04-T04 | Send 1,000 identical records by HTTP and through a real NanoMQ broker, 3 trials each. All records arrive, and an unacknowledged publish is never reported as success. Passed on one computer. Two-laptop and broker-failure trials pending. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
