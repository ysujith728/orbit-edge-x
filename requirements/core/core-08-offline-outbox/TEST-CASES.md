# CORE-08 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C08-T01 | Feed fixture (Track/detection fixtures, injected fake sender and acknowledgements); verify persistent pending events, retry/dead-letter counts matches the expected contract. |
| C08-T02 | Test disconnected insert, restart, duplicate ack, timeout, partial replay, invalid ack and cap exhaustion; verify exact unique accepted events on recovery. |
| C08-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
