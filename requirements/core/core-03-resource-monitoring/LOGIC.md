# CORE-03 — Processing logic

1. Validate injected sample provider or psutil/os measurement; fake workload metrics. Reject malformed or unsupported versions without corrupting existing state.
2. Sample CPU and RAM every two seconds, track queue/inference timing and optional RTT, GPU or battery. Detect absent signals and label null. Include sequence and UTC time. Profile by model/provider with fixed warm-up/run.
3. Produce telemetry envelope, profile throughput/latency table with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
