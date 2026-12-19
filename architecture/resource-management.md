# Resource management and scheduling

## Capacity model

Inventory CPU cores and inference throughput per model/profile, available RAM bytes, storage quota, supported providers, link RTT and estimated goodput. Measure optional battery/thermal/GPU data only when exposed. Reserve CPU and RAM for local capture, control plane and system. Sample every 2 s initially; stale after 6 s. Cap frame queue at 8 (drop oldest with count), task queue at 16 (reject/backpressure) and outbox at 10,000 events or 50 MiB (alert and explicitly count retention loss). Calibrate thresholds on actual hardware.

## Placement algorithm

1. Filter workers by heartbeat freshness, role/drain, model/provider, memory reserve, reachable payload, queue and deadline feasibility. If no feasible remote candidate, choose permitted local profile or reject with reason.
2. Predict short-horizon pressure using EWMA and trend slope over recent fresh samples. Initial forecast horizon 5–15 seconds. Evaluate forecast error against last-sample and reactive baseline.
3. For each candidate estimate completion = queue wait + inference duration + payload transfer time + link delay + any warm-up. Use profile benchmark, measured transfer goodput and RTT; uncertain values receive conservative bounds.
4. Normalize estimated lateness, predicted utilization, memory pressure and network cost to [0,1]. Example starting score (lower is better) = 0.45 lateness + 0.25 utilization + 0.15 memory pressure + 0.15 transfer cost. Use stable node ID tie-break. Handover context may increase priority or reserve a small bounded capacity when confidence exceeds calibrated threshold.
5. Require a material benefit (start at 15% predicted completion improvement), cooldown (start 10 s) and atomic reservation before issuing a remote command. Record alternatives, reasons, forecast inputs and outcome.
6. Local adaptive policy selects high/medium/low profiles using queue pressure and measured latency; minimum detection quality is enforced. Require multiple consecutive threshold crossings to switch, and cooldown before restoring quality.

## Research comparisons

Static round-robin, reactive least-loaded and predictive context-aware policies run against matched workload. Compare offload bytes, completion latency, deadline misses, detection quality, decision oscillation and throughput. Ablate handover hints and adaptation independently. Energy is optional using available measured device power or explicitly labeled proxy (CPU time); do not treat utilization as watts.

## Failure and saturation

Loss of candidate or expired deadline cancels reservation and triggers bounded retry or local policy. A task with stale assignment epoch cannot overwrite current result. If no quorum, suspend global placements and let worker operate within last allowed local policy. Record stale sample and failed capacity reservation as decision outcomes.
