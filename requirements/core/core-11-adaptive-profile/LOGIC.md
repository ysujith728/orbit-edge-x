# CORE-11 — Processing logic

1. Validate fixture resource pressure, latency/queue and calibrated profile table. Reject malformed or unsupported versions without corrupting existing state.
2. Choose allowed high/medium/low profiles with a minimum quality threshold. Implement consecutive threshold crossings, hysteresis, safe cooldown and restore. Produce run manifest and counters for static vs adaptive comparisons. Bhavith supplies detector profile measurements.
3. Produce profilepolicy, reasons and metrics run record with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
