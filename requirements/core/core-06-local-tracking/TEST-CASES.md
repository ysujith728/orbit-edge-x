# CORE-06 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C06-T01 | Feed fixture (Fixture detections per frame with timestamps and optional labeled clip); verify trackevent, track lifecycle and id metrics matches the expected contract. |
| C06-T02 | Test moving object, two crossing objects, missed detection, stale/out-of-order frame, ID reset on source restart; measure ID switches on labeled fixture. |
| C06-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
