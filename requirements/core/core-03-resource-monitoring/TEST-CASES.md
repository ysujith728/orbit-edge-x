# CORE-03 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C03-T01 | Feed fixture (Injected sample provider or psutil/OS measurement; fake workload metrics); verify telemetry envelope, profile throughput/latency table matches the expected contract. |
| C03-T02 | Test simulated load, missing sensor, staleness, invalid range, clock behavior, and real device sampling. |
| C03-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
