# CORE-01 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C01-T01 | Feed fixture (Registration JSON and injected clock); verify membership snapshot, node/camera directory and status events matches the expected contract. |
| C01-T02 | Use a fake clock and three independent registration fixtures. Test valid/invalid token, reconnect, duplicate identity, stale heartbeat, timeout and draining. |
| C01-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
