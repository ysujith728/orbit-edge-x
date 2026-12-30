# CORE-09 — Acceptance cases

| Case | Procedure and expected evidence |
|---|---|
| C09-T01 | Feed fixture (Fixture snapshot/delta stream or API adapter); verify browser overview, node details, decision/recovery timeline matches the expected contract. |
| C09-T02 | Test 1–5 nodes, reconnect/gap, missing GPU, stale event, no leader, and responsive screen. Fixture view clearly labeled; actual LAN validation INT-02. |
| C09-T03 | Run the component without peer implementation; include invocation, fixture and observed result. |
| C09-T04 | Show links, one expected arrival, one alert, a search answer that names a missing laptop, and a rehearsal result. Older Heads without these fields still work. |
| C09-T05 | A missing person changes the headline, the site map and the browser tab. A review clears them and changes the score. |
| C09-T06 | Every page fits a 390 pixel phone, in both themes and at projector size, without sideways scrolling. |
| C09-T07 | Remove a configured feed or give its link the wrong worker. Verify the denominator, affected route and warning. Check no Head, empty site and expired readings. |
| C09-T08 | Choose two laptops and Camera outage. Expect 1/2 feeds, 2/2 workers, 0/1 routes and no invented missing alert. Inspect the affected worker via keyboard. |
| C09-T09 | Change the video model. Only estimated bytes change. Test zero duration, zero payload, invalid inputs and payload larger than the model. |

Record run date, code commit, environment and passing/failing outcomes in [BUILD-NOTES](BUILD-NOTES.md). Integration evidence is tracked separately.
