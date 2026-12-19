# CORE-01 — Processing logic

1. Validate registration json and injected clock. Reject malformed or unsupported versions without corrupting existing state.
2. Implement persistent IDs, authenticated enroll, capabilities and heartbeat state machine. Store by node ID, reject conflicting identities, update monotonic sequence, expire after three heartbeat misses, drain before removal.
3. Produce membership snapshot, node/camera directory and status events with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
