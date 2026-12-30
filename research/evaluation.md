# Evaluation and experimental protocol

## Services and measurements

| Service | Component metric | System/problem metric |
|---|---|---|
| Cluster discovery/health | join latency, heartbeat freshness, stale count | unavailable-worker detection time |
| Local camera inference | FPS, p50/p95 per-frame processing, precision/recall on labeled subset | end-to-end event latency and processed frames |
| Tracking and handover | ID switches, association precision/recall, top-1 next-camera prediction | successful journeys / labeled journeys |
| Resource prediction/scheduling | forecast MAE, p95 decision latency, task completion, missed deadline ratio | throughput, latency under overload, resource balance |
| Adaptation/offload | transfer bytes/time, profile changes, remote success rate, quality | latency/throughput vs quality, CPU/RAM, traffic |
| Offline/recovery | unique deliveries after replay, duplicate/retry counts, election and reconnect latency | availability, service interruption, data loss |
| Missing arrival | missed alerts, false alerts, alert delay, unverifiable count | people who needed checking and were reported |
| Edge search | correct matches, answer time, bytes returned, laptops that answered | time to find a lost item |
| What-if rehearsal | predicted destination compared with the real one | cameras covered after a failure |
| Dashboard | update latency and reconnect/resnapshot time | operator visibility during failures |

## Definitions

- FPS = completed processed frames / active processing seconds; capture and processed counts both reported.
- Latency = timestamp of useful result minus capture timestamp only after clock verification; use local monotonic stage timings and RTT otherwise. Report median and p95 in ms.
- Delivery ratio = unique accepted events / unique generated events, measured over a specified collection and drain interval.
- Deadline miss = tasks completed after deadline or expired / total submitted. Throughput = successful tasks / elapsed seconds.
- Downtime = seconds service capability is unavailable, separately track control and edge inference.
- Bandwidth = bytes transmitted by measured interface / seconds; separate payload-only bytes, protocol overhead and previews.
- Quality = labeled precision = TP/(TP+FP), recall = TP/(TP+FN); association correctness and ID switches against annotated tracks. Report undefined denominators as N/A.
- Energy where supported = measured joules or average watts from instrumented device; CPU time is an alternative labeled proxy.

## Controlled comparison

Use same clip(s), frame resolution/rate, duration, device count, model checksums, network and power mode:

1. Centralized analytics (raw input sent to one processing host).
2. Independent local workers (no orchestration/association sharing).
3. Static hierarchical placement.
4. Proposed reactive scheduler and predictive scheduler with adaptive profiles/handover.
5. Ablation: remove handover context; remove quality adaptation; disable offload.

Pilot with 3 × 60-second trials per available setting after warm-up. Randomize run order when possible; run at 1, 2, 3, 4 workers. Record run-level values, median and spread, plus aggregate p95 where raw samples retained. Avoid combining synthetic and physical runs. Report missing conditions and failures. Do not use starter payload comparison as an actual network bandwidth measurement.

## Missing arrival trial

Use the [field guide and paired scorer](../review-1/field-guide.md). Keep the generated plan and raw labels in ignored `runtime/`. Compare both methods on the same walk. Record the actual input type, not just the declared command-line mode.

1. Place two phones with a hidden gap between them. Time 10 normal walks to set the waiting time.
2. Do 20 labelled walks in random order: 10 arrive, 5 turn back or stop, and 5 happen while phone 2 is switched off.
3. Record the expected and reported result of each walk.
4. Compare with a plain timer that does not check whether the camera was working.
5. Report missed alerts, false alerts and "could not be checked" separately. With 20 walks, give counts rather than broad percentages.

## Run manifest

| Field | Value |
|---|---|
| run_id / UTC start / operator | |
| commit / dependency versions / model hash | |
| source / consent / annotation | |
| host hardware + OS / voter layout / network | |
| scenario / baseline / seed / duration / warmup | |
| resolution/FPS, thresholds, policy and queue bounds | |
| counters, timing and source logs | |
| limitations / failure cleanup / reviewer | |

## Fault scenarios

Bounded resource pressure, packet delay/loss, worker outage, Head failure with majority, no-majority and restore. Capture baseline and injected time window, post-fault metrics, recovery delay and any dropped data. Restore all test settings, verify health. Record exact failure mode and distinguish app-level simulation from actual component failure.
