# Resource management and scheduling

## In plain words

Each laptop has limited CPU, memory and network. Every 2 seconds it reports how busy it is. For each task the scheduler removes laptops that cannot do the work, estimates when each remaining laptop would finish, and picks the best.

**Example.** Laptop A is at 50%, then 75%, then 95% CPU, so its forecast is 100%. A single jump is ignored, because it is usually noise. Its 100 ms task is expected to take 200 ms. Laptop B is idle and would take 105 ms including the network. The work goes to B, and the dashboard can show why.

| Resource | How we manage it |
|---|---|
| CPU | Measured every 2 s, forecast 5 s ahead |
| Memory | 256 MB always kept free on each laptop |
| Storage | Outbox limited to 10,000 records or 50 MiB. Search records limited to 10,000 rows or 24 hours |
| Network | Only metadata is sent. Transfer time is part of the placement estimate |
| Energy | Quiet cameras are analysed less often and wake for a predicted arrival (CORE-17) |
| Service placement | The scheduler scores each laptop and gives a reason for each refusal |
| Task scheduling | Static, reactive and predictive methods are available for comparison |

**Honest limit.** On real readings this forecast was less accurate than assuming no change ([experiment 7](../review-1/08-prototype.md#experiment-7-is-the-cpu-forecast-any-good)). It stays in use because it only matters above 80% CPU, and it must be proven or replaced after Review 1.

## Saving power without missing people

Looking at an empty corridor 5 times a second wastes power. CORE-17 slows quiet cameras and uses the handover prediction to speed up the right one in time.

| Measured on one laptop, YOLO11n, quiet still picture, 10 s | Pictures | CPU time |
|---|---|---|
| Fixed, 5 per second | 48 and 48 | 60.0 s and 58.9 s |
| Paced, 1 per second when quiet | 9 and 11 | 19.0 s and 16.0 s |

CPU time is used here as an estimate of energy, not a power measurement. The default quiet rate is 2 per second, which saves less. A busy camera saves nothing.

## Capacity model

Inventory CPU cores and inference throughput per model/profile, available RAM bytes, storage quota, supported providers, link RTT and estimated goodput. Measure optional battery/thermal/GPU data only when exposed. Reserve CPU and RAM for local capture, control plane and system. Sample every 2 s initially; stale after 6 s. Cap frame queue at 8 (drop oldest with count), task queue at 16 (reject/backpressure) and outbox at 10,000 events or 50 MiB (alert and explicitly count retention loss). Calibrate thresholds on actual hardware.

## Placement algorithm

1. Filter workers by heartbeat freshness, role/drain, model/provider, memory reserve, reachable payload, queue and deadline feasibility. If no feasible remote candidate, choose permitted local profile or reject with reason.
2. Predict short-horizon pressure using EWMA and trend slope over recent fresh samples. Initial forecast horizon 5–15 seconds. Evaluate forecast error against last-sample and reactive baseline.
3. For each candidate estimate completion = queue wait + inference duration + payload transfer time + link delay + any warm-up. Use profile benchmark, measured transfer goodput and RTT; uncertain values receive conservative bounds.
4. Normalize estimated lateness, predicted utilization, memory pressure and network cost to [0,1]. Example starting score (lower is better) = 0.45 lateness + 0.25 utilization + 0.15 memory pressure + 0.15 transfer cost. Use stable node ID tie-break. In predictive mode, inference time is stretched when the CPU forecast passes 80%, up to twice as long at 100%, so work moves before the queue grows. A handover hint with at least 0.75 confidence counts as one extra job on the laptop that owns the next camera, which keeps room for the expected arrival. The 80%, twofold and 0.75 values are starting points to calibrate.
5. Require a material benefit (start at 15% predicted completion improvement), cooldown (start 10 s) and atomic reservation before issuing a remote command. Record alternatives, reasons, forecast inputs and outcome.
6. Local adaptive policy selects high/medium/low profiles using queue pressure and measured latency; minimum detection quality is enforced. Require multiple consecutive threshold crossings to switch, and cooldown before restoring quality.

## Research comparisons

Static round-robin, reactive least-loaded and predictive context-aware policies run against matched workload. Compare offload bytes, completion latency, deadline misses, detection quality, decision oscillation and throughput. Ablate handover hints and adaptation independently. Energy is optional using available measured device power or explicitly labeled proxy (CPU time); do not treat utilization as watts.

## Failure and saturation

Loss of candidate or expired deadline cancels reservation and triggers bounded retry or local policy. A task with stale assignment epoch cannot overwrite current result. If no quorum, suspend global placements and let worker operate within last allowed local policy. Record stale sample and failed capacity reservation as decision outcomes.
