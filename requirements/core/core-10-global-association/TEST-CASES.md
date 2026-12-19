# CORE-10 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C10-T01 | Feed fixture (Stored TrackEvent fixtures, camera adjacency and arrival windows); verify globaltrack id, association confidence and journey events matches the expected contract. |
| C10-T02 | Test same object A→B, different object, ambiguous match, expired window, clock uncertainty, duplicate event and disconnected peer; report association precision/recall. |
| C10-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
