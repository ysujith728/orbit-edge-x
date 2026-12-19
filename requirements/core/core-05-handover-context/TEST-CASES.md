# CORE-05 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C05-T01 | Feed fixture (Static camera adjacency, synthetic TrackEvent sequence and labeled next camera); verify candidate camera, confidence, predicted arrival, expiry matches the expected contract. |
| C05-T02 | Test A→B crossing, no adjacent camera, ambiguous routes, expired and duplicate hints; evaluate top-1 on labeled route fixture. |
| C05-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
