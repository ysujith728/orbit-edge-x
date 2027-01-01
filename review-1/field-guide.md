# Review 1 • Demonstration and field guide

**Question for the panel** — Two phones watch the ends of a stairway. If a walker fails to appear, how can an operator tell a missed arrival from a lost camera feed?

The system routes a check to a person. It cannot infer a fall, identify an individual or guarantee safety. Use consenting volunteers in a controlled setting with another person observing the route. Simulate a stop on a level, clear section. Keep names, raw images, network addresses, keys and personal notes out of the published evidence.

## Show the system in three minutes

Use [PR #76](https://github.com/ysujith728/orbit-edge-x/pull/76) or a revision containing it. Build once using the [quick start](../README.md#try-it-on-one-computer). Run `python -m orbit_edge.live demo --open`. Say **generated pictures, two local workers, one physical machine**. The demo uses actual HTTP, event updates and local processing. The sample selector uses fixtures. Use the [LAN setup](../docs/SETUP.md) for physical evidence.

| Time | Presenter | Action and evidence |
|---|---|---|
| 0:00–0:35 | Sujith | Show Watch. Follow phone → worker → Head in Edge paths. The Head coordinates metadata. A working feed says nothing about whether a person arrived. |
| 0:35–1:10 | Bhavith | Show the predicted path and camera wake-up. Explain the missed-arrival alert, review it after checking, then ask `blue person last 5 minutes`. Explain why a crowd can fool label-only matching. |
| 1:10–1:45 | Vignesh | Select the worker to inspect CPU, memory, queue and RTT. Rehearse failure. Explain that the chart forecasts resource demand and the route predicts travel. The CPU forecast still loses to the persistence baseline. |
| 1:45–2:20 | Harshith | On the testbed interrupt only phone 2. For a fixture alternative switch to Sample, 2 laptops, Camera outage. Two workers remain active but the route has zero verified pairs. Explain what the operator checks before escalating. |
| 2:20–3:00 | Sujith | Return to Live, reconnect if needed and open Results. Change only the model bitrate. Show the downloaded report, state its input type and contrast the model with the interface trial below. |

If there is no live equipment, show the generated demo and fixture explicitly. If a run fails, preserve the failure and its reason. Do not silently replace a failed physical observation with a generated result.

## Testbed and handoffs

```mermaid
flowchart LR
  P1[Phone 1] -->|Wi-Fi video| W1[Worker A • detector + local tracks]
  P2[Phone 2] -->|Wi-Fi video| W2[Worker B • detector + local tracks]
  W1 --> Q1[(Local outbox A)]
  W2 --> Q2[(Local outbox B)]
  Q1 -->|HTTP records| H[Fixed Head on laptop A]
  Q2 -->|HTTP records| H
  H -->|Wake hint via poll| W2
  H -->|Snapshot + WebSocket| UI[Local browser on A]
  B[Separate adapter trial] -.->|MQTT QoS 1| M[NanoMQ]
```

A hosts worker A and the Head on one CPU budget. B hosts worker B. No cloud service is involved. The optional broker trial is separate from the live HTTP path. Record actual device specs in [inventory](hardware-inventory.md), including device B even when both programs work on A.

| By (IST) | Owner and peer | Deliverable |
|---|---|---|
| 2 Jan | Sujith → Vignesh | [#73](https://github.com/ysujith728/orbit-edge-x/issues/73) projector pass, phone layout, outage fixture and report comparison. Pin one revision for the run. |
| 2 Jan | All four | Hardware rows, assigned paper notes and local demo. Run `python -m orbit_edge.live check` before the physical session. |
| 3–4 Jan | Bhavith → Vignesh | [#3](https://github.com/ysujith728/orbit-edge-x/issues/3) consented detection example, independent labels and timer observations for [#43](https://github.com/ysujith728/orbit-edge-x/issues/43). |
| 3–4 Jan | Vignesh → Sujith | [#74](https://github.com/ysujith728/orbit-edge-x/issues/74) matched network windows, compute and delay table. |
| 3–4 Jan | Harshith → Sujith | [#75](https://github.com/ysujith728/orbit-edge-x/issues/75) phone, worker and Head outages separately. Run the broker trial if available. |
| 4 Jan | Sujith → Harshith | [#14](https://github.com/ysujith728/orbit-edge-x/issues/14) reconcile [I01-T01–T11](../requirements/integration/int-01-review-vertical-slice/TEST-CASES.md) and the evidence below. Document unresolved cases. |
| 5 Jan | Everyone | Freeze changes except urgent fixes. Two rehearsals, one local backup recording, nine sections checked against the [rubric index](README.md). |

## Experiment A · Does camera health prevent misleading alerts?

Bhavith observes ground truth independently. Sujith records the first decision at the deadline, before a late arrival changes it. Calibrate on ten normal journeys first and freeze the route thresholds. Use the same sightings, departure and deadline for both methods. A plain timer ignores camera health. Record whether the timer started and whether any qualifying arrival was seen before expiry. A timer that started and expired without a sighting produces `missing`. If no timer started, record `silent`.

```sh
python experiments/review1_walks.py plan runtime/walks.csv --seed 20270104
# Complete both method columns during the trial, then score that file.
python experiments/review1_walks.py score runtime/walks.csv --seed 20270104 --mode physical
```

- The file is generated once without outcomes. Keep row order, walk ID and condition unchanged. A new session needs a new filename. The default scoring mode is rehearsal. The operator declares the source, so retain a signed manifest alongside the output.
- **arrive** means a normal completed walk (10), **stop** a deliberate stop before the destination (5), **blind** a normal walk with the destination camera disconnected during the wait (5). Restore camera health before the next observation. Document deviations and repeat the block if the design changes.
- Fill `edge` and `timer` with `arrived`, `missing` or `silent`. Only the edge can explicitly return `unverifiable`. Silence means there was no decision after observation through the full deadline. Leave unobserved cells blank. The scorer rejects incomplete pairs.
- Report missed stops and false alerts on the 15 observable walks. Report all five blind outcomes separately. An explicit abstention and a silent failure are different. Show counts and denominators. Precision is undefined without any positive predictions. Do not substitute the operator's cumulative alert score for independently labelled trials.

## Experiment B · What work moved to the edge?

Vignesh uses the same consented input, resolution, model, pacing and warm-up for three alternating pairs of 60 s windows. In the central case B forwards one encoded stream to A for analysis. In the edge case B analyses that source locally and forwards metadata. Verify the transport path first. If the central path is unavailable, leave it pending. Do not substitute the slider estimate.

| Run and mode | B interface TX start/end (bytes) | Seconds | Analysed frames | Process CPU seconds A/B | p95 delay and sample count | Drops / background traffic |
|---|---|---|---|---|---|---|
| Containers on one computer, 2 January | [Experiment 13](08-prototype.md): central 711 KB/s, edge 38 KB/s | 60 | 277 and 272 | 262 / 0.5 and 4 / 267 | see Experiment 13 | Isolated network. Drops not recorded |
| Pending physical pair | — | — | — | — | — | — |

Use the same B interface, subtract start from end and divide by elapsed seconds. Reject reset counters. Isolate unrelated traffic, check clocks and record the median and range across windows. Report input and processed FPS separately. CPU seconds are a compute proxy. Joules require separate instrumentation.

![Modelled video and actual HTTP body counter from a generated run](../docs/images/edge-traffic.png)

In this **one-host generated example**, the Head counted about 20 KB over 17 s. Two hypothetical 2 Mbps streams would carry 8.5 MB over that time. The counter covers request bodies on the stream-update and track paths and can include retries or rejected messages. It excludes video to workers, headers, polling and other traffic. This arithmetic alone cannot establish LAN savings.

## Experiment C · What survives failure?

Harshith records UTC start, injected fault, observed transition, recovery time, counts and cleanup for each case. Re-establish coverage before the next fault.

| Fault | Evidence to preserve | Interpretation |
|---|---|---|
| Destination phone off | Healthy worker, failed feed, arrival outcome | Check the camera. Avoid claiming the walker is missing. |
| Worker stopped | Timestamp when stopped and first stale/offline indication, compare with 6 s target | Its own camera analysis stops. Reassignment is a rehearsal until INT-04. |
| Head stopped for 30 s | Download report before stop, track local frame progress, queue depth, drops and unique IDs through drain. Download again after restart | Compare unique generated and accepted ID sets across both intervals. A restart resets process counters. Pending predictions can be lost. |
| Optional NanoMQ unavailable | Separate adapter test, delivery, acknowledgement and recovery over the same event set | Record broker version and connection reuse. Live HTTP is independent of this test. |

## Evidence to submit

Keep raw evidence private. Attach a sanitized summary to the owner issue. Use one row per mode, trial and failure. A missing value is **unavailable**. A measured zero is **0**.

| UTC / run ID | Git SHA / model / profile | Source and consent | Devices / network | Scenario / baseline | Result and sample count | Limitation / restored? | Owner / reviewer |
|---|---|---|---|---|---|---|---|
| Pending | — | — | — | — | — | — | — |

The [evaluation protocol](../research/evaluation.md) defines delivery, latency, throughput and comparison rules. INT-01 acceptance still requires the physical checks. Later integration cores retain their own gates.
