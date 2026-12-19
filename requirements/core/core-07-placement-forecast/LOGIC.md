# CORE-07 — Processing logic

1. Validate synthetic worker capacity/telemetry history, task and handover hint fixtures. Reject malformed or unsupported versions without corrupting existing state.
2. Implement hard feasibility filter, EWMA/trend forecast, weighted normalized completion/pressure/cost score, baseline static/reactive, tie-break and reservation interface. Apply cooldown and minimum benefit. No network dependency.
3. Produce placementdecision and candidate rejection reasons with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
