# CORE-07 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C07-T01 | Feed fixture (Synthetic worker capacity/telemetry history, task and handover hint fixtures); verify placementdecision and candidate rejection reasons matches the expected contract. |
| C07-T02 | Test stale telemetry, no feasible node, incompatible provider, capacity limit, tie, simulated impending overload and hint expiry; compare predicted decisions to baseline. |
| C07-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |
| C07-T04 | Forecast overload on the local laptop with an idle peer: work moves. A moderate forecast: work stays local. Static and reactive estimates do not change. |
| C07-T05 | A valid hint makes the next camera's laptop less likely to get other work. An expired hint has no effect. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
