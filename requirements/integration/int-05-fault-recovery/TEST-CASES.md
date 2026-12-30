# INT-05 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| I05-T01 | Worker, Head, phone, Wi-Fi and Head with worker, one at a time | Watched again within 30 s, or a clear message says why not |
| I05-T02 | Records after each failure | None lost and none counted twice |
| I05-T03 | An arrival that was pending | Still completed or alerted |
| I05-T04 | Two of three laptops lost | Remaining laptop keeps analysing and says that coordination has stopped |

Record the date, code version, devices, input type and measured values in the [build notes](BUILD-NOTES.md).
