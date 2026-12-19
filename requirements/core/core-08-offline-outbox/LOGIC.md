# CORE-08 — Processing logic

1. Validate track/detection fixtures, injected fake sender and acknowledgements. Reject malformed or unsupported versions without corrupting existing state.
2. Use SQLite transactional insertion by event_id, bounded storage, retry with capped exponential delay and jitter, delete only on valid ack. Reopen database and resume. Receiver fixture uses unique event IDs.
3. Produce persistent pending events, retry/dead-letter counts with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
