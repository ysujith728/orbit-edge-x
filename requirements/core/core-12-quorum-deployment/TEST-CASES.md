# CORE-12 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C12-T01 | Feed fixture (Three-voter sandbox/etcd test cluster, fake worker and assignment fixtures); verify leader lease, epoch, persisted authoritative assignments, deploy/health scripts matches the expected contract. |
| C12-T02 | Test majority failover, minority partition, stale former Head, concurrent assignment, restart persistence, failed lease and restoration. Label local simulated voters separately from physical devices. |
| C12-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
