# CORE-20 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C20-T01 | Fewer than 20 journeys | No suggestion |
| C20-T02 | Generated times with a known spread | Suggestion within 10% of the true 95th percentile |
| C20-T03 | A few people stop to talk | They do not stretch the limit without a warning |
| C20-T04 | Accept, then restore | Limits change and return |
| C20-T05 | Same labelled walks, before and after | False and missed alerts compared |

Record the date, code version, devices, input type and measured values in the [build notes](BUILD-NOTES.md).
