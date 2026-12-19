# INT-01 — Integration flow

1. Pin accepted component revisions (C01 + C02 + C03 + C04); wire adapters using shared contract fields.
2. Connect registry, event adapter and capture pipeline; verify enrollment, heartbeat and Head receipt on two authorized LAN devices. Keep starter as fallback if component unready.
3. Trigger the expected failure or degraded path and observe the end-to-end behavior, then restore the testbed.
4. Capture actual outcomes, timing, topology and component commits.
