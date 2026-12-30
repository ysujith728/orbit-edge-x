# CORE-19 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C19-T01 | Capture traffic between two laptops | No record text is readable |
| C19-T02 | Wrong or expired certificate | Refused with a clear message |
| C19-T03 | Remove one laptop | It is refused within 6 s and the others are unaffected |
| C19-T04 | A setup file is used on a second laptop at the same time | Refused, and shown on the dashboard |
| C19-T05 | Compare HTTP and HTTPS | Added delay reported for 1,000 records |

Record the date, code version, devices, input type and measured values in the [build notes](BUILD-NOTES.md).
