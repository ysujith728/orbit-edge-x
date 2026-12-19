# INT-03 — Integration flow

1. Pin accepted component revisions (C02 + C06 + C10 + C05); wire adapters using shared contract fields.
2. Connect capture and tracker, send compact track events to association, calculate topology hint. Compare actual controlled A→B journey to annotation.
3. Trigger the expected failure or degraded path and observe the end-to-end behavior, then restore the testbed.
4. Capture actual outcomes, timing, topology and component commits.
