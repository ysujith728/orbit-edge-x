# CORE-11 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C11-T01 | Feed fixture (Fixture resource pressure, latency/queue and calibrated profile table); verify profilepolicy, reasons and metrics run record matches the expected contract. |
| C11-T02 | Test overload transition, lower bound, stable workload (no thrash), recovery, invalid profile table, missing telemetry; compare fixture decisions and later actual quality. |
| C11-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
