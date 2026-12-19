# CORE-06 — Processing logic

1. Validate fixture detections per frame with timestamps and optional labeled clip. Reject malformed or unsupported versions without corrupting existing state.
2. Start with IoU/centroid association and motion prediction; deterministic matching with thresholds. Maintain per-camera track state, age unmatched tracks, and emit track exits. Use stored fixture detections until C02 is integrated.
3. Produce trackevent, track lifecycle and id metrics with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
