# CORE-11 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C11-T01 | CPU jumps for one reading | No change |
| C11-T02 | Overload continues | One step down, with a reason on the System page |
| C11-T03 | A camera is waiting for an arrival | Its quality is never lowered |
| C11-T04 | Load goes up and down around the limit | No more than one change in 10 seconds |
| C11-T05 | Same clip at fixed and adaptive quality | Delay, CPU and recall reported together, even if the result is worse |

Record the date, code version, devices, input type and measured values in the [build notes](BUILD-NOTES.md).
