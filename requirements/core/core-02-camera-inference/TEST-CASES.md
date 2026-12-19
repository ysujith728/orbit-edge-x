# CORE-02 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C02-T01 | Feed fixture (Synthetic pixels, prerecorded clip or webcam and detector/profile adapter); verify frame and detectionevent; timing and dropped-frame counters matches the expected contract. |
| C02-T02 | Run fixture detector, consented clip, unavailable webcam, CPU fallback, changing resolution, and queue saturation. Include annotated sample and recorded FPS/latency. |
| C02-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
