# CORE-14 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C14-T01 | Arrival in time | no alert |
| C14-T02 | No arrival | one `missing` alert after the deadline, then `arrived_late` if seen later |
| C14-T03 | The next camera was down | `unverifiable`, never `missing` |
| C14-T04 | Two people leave and one arrives | only one is completed |
| C14-T05 | Someone was already standing at the next camera | does not count as an arrival |
| C14-T06 | Consented walkers, physical cameras | at least 20 labelled walks with missed and false alert counts. **Pending** |
