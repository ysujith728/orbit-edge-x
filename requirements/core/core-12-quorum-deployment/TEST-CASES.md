# CORE-12 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C12-T01 | Stop the Head laptop | New Head within 15 s, 5 trials, time recorded |
| C12-T02 | The old Head returns | Its commands are refused and it becomes a candidate |
| C12-T03 | Only one voter is left | No Head, analysis continues, no records lost |
| C12-T04 | Two candidates start together | Exactly one Head |
| C12-T05 | Restart all laptops | Alerts and reviews are still there |

Record the date, code version, devices, input type and measured values in the [build notes](BUILD-NOTES.md).
