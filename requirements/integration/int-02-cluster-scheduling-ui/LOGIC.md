# INT-02 — Integration flow

1. Pin accepted component revisions (C01 + C03 + C07 + C09); wire adapters using shared contract fields.
2. Wire registry snapshots and telemetry into scheduler, publish reasons to dashboard, update on join/drain and handle stale candidates.
3. Trigger the expected failure or degraded path and observe the end-to-end behavior, then restore the testbed.
4. Capture actual outcomes, timing, topology and component commits.
