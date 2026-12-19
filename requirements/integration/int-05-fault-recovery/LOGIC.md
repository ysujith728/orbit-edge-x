# INT-05 — Integration flow

1. Pin accepted component revisions (C08 + C12 + C01 + C09 + INT-04); wire adapters using shared contract fields.
2. Integrate durable events, authority store, membership and UI; demonstrate controlled worker/head outage, safe degraded operation, resnapshot. Harshith reviews epoch semantics.
3. Trigger the expected failure or degraded path and observe the end-to-end behavior, then restore the testbed.
4. Capture actual outcomes, timing, topology and component commits.
