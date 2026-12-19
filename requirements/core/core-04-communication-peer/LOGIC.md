# CORE-04 — Processing logic

1. Validate mock receiver, event and peertask fixtures. Reject malformed or unsupported versions without corrupting existing state.
2. Implement transport interface send_event and submit_task. Use HTTP adapter first; optional NanoMQ publishes metadata QoS 1. Bound payload size, deadline and retries, validate task IDs/attempts/epochs, reject unsupported capability. Inject timeouts.
3. Produce acknowledgement, correlated taskresult and link timing with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
