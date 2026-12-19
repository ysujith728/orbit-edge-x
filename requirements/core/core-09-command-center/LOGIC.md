# CORE-09 — Processing logic

1. Validate fixture snapshot/delta stream or api adapter. Reject malformed or unsupported versions without corrupting existing state.
2. Use React + TypeScript after fixtures agree. Show live vs fixture modes, actual timestamps, stale/offline states, dynamic camera grid and topology. Connect snapshot then ordered deltas; reconnect on gap. Add experiment views after basic flow.
3. Produce browser overview, node details, decision/recovery timeline with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
