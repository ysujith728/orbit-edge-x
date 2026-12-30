# Statement of Requirements

**Version 1.3 · owner: all members · 30 December 2026**

Version 1.3 clarifies the evidence for SOR-12, SOR-17 and SOR-19. The wire format stays at v1. Version 1.2 added SOR-22 to SOR-25. New to the project? Read the [project guide](../docs/GUIDE.md) first.

## SOR-00 — Objective and scope

Build an offline-capable, self-organizing hierarchical edge framework on ordinary laptops with camera analytics as its demonstrator. Evaluate predictive, context-aware resource orchestration as an end-to-end system through workload-quality and reliability measurements. Preserve metadata locality, heterogeneous execution and transparent decisions with scoped experiments. A practical contribution is the combination of camera handover hints with measured compute pressure to improve placement; novelty and gains require evidence.

Core scope includes dynamic membership, telemetry, scheduling, adaptive local analytics, cross-camera tracking/handover, selective offload, durable event delivery, quorum-based leadership and a Command Center. Advanced energy/sleep-wake, collaborative second opinion and expanded benchmark scenarios follow the core gates. Explicitly defer 3D visualization, custom consensus, arbitrary process migration, facial identification and production internet exposure.

## Functional requirements

| ID | Requirement / acceptance evidence | Owner / core |
|---|---|---|
| SOR-01 | Workers use persistent IDs, bootstrap address, authenticated enrollment, capability and camera inventory; dynamic join/drain/health updates visible | Sujith C01 |
| SOR-02 | Sample real CPU, available RAM, queue depth, inference latency, link RTT and optional GPU/battery; stale/missing marked | Vignesh C03 |
| SOR-03 | Profile candidates, forecast pressure, filter compatibility/capacity/deadline constraints, explain placement and reject unavailable candidates | Vignesh C07 |
| SOR-04 | Capture webcam or consented video and run local object detector with CPU fallback and configurable rate/resolution; emit versioned detections | Bhavith C02 |
| SOR-05 | Track locally with stable short-lived IDs; quantify tracking quality on labeled clip | Bhavith C06 |
| SOR-06 | Associate track IDs between configured camera pairs with confidence, time gate and ambiguity handling | Bhavith C10 |
| SOR-07 | Predict handover candidates from topology and track movement, expire hints and give scheduler context | Sujith C05 |
| SOR-08 | Select adaptive profiles consistent with minimum quality and deadline, hysteresis and cooldown; expose reason | Vignesh C11 |
| SOR-09 | Send bounded eligible inference task data to peer, return correlated result with timeout/retry and idempotency | Harshith C04 |
| SOR-10 | Preserve local processing on connectivity loss; durable outbox, replay and duplicate suppression | Harshith C08 |
| SOR-11 | Use three voters, majority leadership, persisted assignments and fencing; pause global decisions while no quorum | Harshith C12 |
| SOR-12 | Present live membership, telemetry, analytics, placement reasons and failure state; reconcile UI after reconnect | Sujith C09 |
| SOR-13 | Deploy repeatable native/container system and record configuration, bounded fault experiments, rollback | Harshith C12, INT-05 |
| SOR-14 | Compare centralized, independent, static and adaptive predictive variants; report latency, throughput, traffic, quality, recovery and uncertainty | All, INT-06 |
| SOR-15 | Provide selective workload rescue after failure for externally accessible streams or eligible tasks; built-in camera loss marked unavailable | INT-04/05 |
| SOR-16 | Assess LF Edge and test a NanoMQ metadata transport adapter against HTTP direct transport | Harshith C04 |
| SOR-17 | Deliver review report, evidence, reproducible demo and core handover documentation | All, INT-01/06 |

## Requirements added for the safety use case

| ID | Requirement / acceptance evidence | Example | Owner / core |
|---|---|---|---|
| SOR-18 | Read phone cameras continuously, analyse the newest frame and reconnect after a drop | A 30 FPS phone never falls behind a slower detector | Sujith C13 |
| SOR-19 | Alert when an expected person does not reach the next camera, and say so when it cannot be checked | Left phone 1, never reached phone 2 | Sujith C14 |
| SOR-20 | Search records on every laptop by object, colour and time without moving video | `red backpack last 10 minutes` | Sujith C15 |
| SOR-21 | Rehearse a laptop failure with the real scheduler without changing live state | Phone 1 would move to laptop B | Sujith C16 |
| SOR-22 | Analyse quiet cameras slowly and wake the next camera before a predicted arrival | Phone 2 speeds up 2 seconds early | Sujith C17 |
| SOR-23 | Keep alerts across restarts, record operator reviews, and report measured results without inventing values | 8 real alerts and 1 false give 89% precision | Sujith C18 |

## Review 1 acceptance details

| Requirement | Evidence | Owner |
|---|---|---|
| SOR-12, NFR-10 | Keep configured feeds in the count even before a worker joins. Show a camera outage separately from a worker outage. Pause the overview during resynchronization. [C09-T07–T09](core/core-09-command-center/TEST-CASES.md) | Sujith |
| SOR-17 | Label model assumptions, generated inputs and observations separately. Compare the Head payload counter with a model on screen and use independent interface measurements for the LAN claim. [Field protocol](../review-1/field-guide.md) | Vignesh and Harshith |
| SOR-19 | Score visible and blind walks separately against a paired timer. Record missed detections even if no alert exists. [C14-T06](core/core-14-missing-arrival/TEST-CASES.md) | Sujith and Bhavith |

## Requirements for after Review 1

| ID | Requirement / acceptance evidence | Example | Owner / core |
|---|---|---|---|
| SOR-24 | Encrypt laptop connections and allow one laptop to be removed | Laptop C is lost and its key stops working | Sujith C19 |
| SOR-25 | Suggest route times from completed journeys, applied only by a person | 1 to 8 s becomes 4 to 13 s | Vignesh C20 |

## Nonfunctional requirements

These are initial engineering targets for the controlled 3–4 laptop testbed. Record actual hardware and tune after pilot; report missed targets with cause.

| ID | Quality target | Validation |
|---|---|---|
| NFR-01 | 95th-percentile event-to-Head receipt ≤ 500 ms on uncongested LAN | 3 × 60 s matched runs; clock alignment |
| NFR-02 | ≥ 95% accepted event delivery during normal network operation | unique received / emitted |
| NFR-03 | Head health reflects missed heartbeats within 6 s with 2 s interval, 3 misses | timed disconnect test |
| NFR-04 | With quorum, new Head available within 15 s after crash; zero accepted stale-epoch assignments | controlled kill/rejoin |
| NFR-05 | Worker keeps local camera processing during ≥30 s partition; replay eventually drains after link restores | persisted queue and unique event IDs |
| NFR-06 | Bound frame queue (default 8), task queue (default 16) and outbox (default 10,000 entries or 50 MiB); expose drops | overload and full-storage cases |
| NFR-07 | Authenticated role-scoped endpoints, TLS for extended deployment, no raw video by default | credential and access tests |
| NFR-08 | 2–4 laptops, mixed CPU/GPU when available, no cloud dependency after setup | hardware matrix |
| NFR-09 | Measured accuracy/proxy quality and profile thresholds calibrated per clip/model | annotated evaluation subset |
| NFR-10 | Real-time UI recoverable after event gap; surface stale and unavailable data | disconnect/browser reconnection |
| NFR-11 | Reproducible CLI, version manifests, logs and data usage permissions | clean install and evidence audit |

## Change control

A shared contract change requires review by affected owners. The team records scope, dependency and acceptance impact in the associated PR. Every core references SOR IDs and the test cases that verify it. A planned feature is complete only after its component and required integration gates pass.
