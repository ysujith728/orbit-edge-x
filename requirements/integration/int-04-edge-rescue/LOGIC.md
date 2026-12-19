# INT-04 — Integration flow

1. Pin accepted component revisions (C04 + C07 + C05 + C11 + C02 + C08 (+ INT-03 hints)); wire adapters using shared contract fields.
2. Wire scheduler decision to peer executor and profile policy, return task result only for current attempt and epoch. Persist emitted outcomes; local fallback if remote cost or timeout exceeds benefit.
3. Trigger the expected failure or degraded path and observe the end-to-end behavior, then restore the testbed.
4. Capture actual outcomes, timing, topology and component commits.
