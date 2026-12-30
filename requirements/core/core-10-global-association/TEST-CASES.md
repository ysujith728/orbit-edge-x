# CORE-10 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C10-T01 | One person walks from A to B | Matched |
| C10-T02 | Two people leave, one arrives | Correct one matched, alert for the other |
| C10-T03 | Two people in similar clothes | "Not sure", and nobody is cancelled |
| C10-T04 | Lighting differs between cameras | Result recorded, with an example picture description |
| C10-T05 | Late or repeated records | Same result, no double match |
| C10-T06 | 30 labelled journeys by at least 4 consenting people | Precision at least 90%, recall at least 70%, reported with counts |

Record the date, code version, devices, input type and measured values in the [build notes](BUILD-NOTES.md).
