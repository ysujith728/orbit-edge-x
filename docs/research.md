# Research Direction and Methodology

> **Project Status:** Proposed / Foundation Stage. All contributions, architectures, and evaluation outcomes described in this document represent the **planned research design**—no modules are yet implemented or experimentally validated.

---

## 1. Problem Statement

Real-time multi-camera video analytics increasingly requires low-latency object detection, single-camera tracking, and cross-camera identity association across distributed video feeds. Traditional centralized architectures stream raw video frames from all camera sources to a single server or cloud endpoint, creating severe LAN/backhaul bandwidth bottlenecks, single points of failure, and high end-to-end latency under wireless congestion. Conversely, naive independent edge execution—running inference completely in isolation on each device—fails to utilize idle compute on peer nodes, suffers severe accuracy drops when heterogeneous laptops become overloaded, and cannot maintain global object identities across camera views.

**ORBIT-EDGE X** addresses how a **software-based hierarchical cluster of heterogeneous laptops** over an ordinary LAN/Wi-Fi network can jointly optimize:
1. Local AI video inference and adaptive resource-quality trade-offs,
2. Predictive, network- and resource-aware task scheduling and migration,
3. Collaborative cross-camera tracking via compact metadata exchange, and
4. Fault-tolerant operation across transient network disconnections, Worker crashes, and Head Node failures.

---

## 2. Motivation

- **Bandwidth vs. Accuracy Tension:** Raw HD video streams consume tens of Mbps per camera, whereas structured tracking metadata and compact Re-ID embeddings (e.g., 512-D vectors on tracklet keyframes) consume orders of magnitude less bandwidth ([Shi et al., 2016](./research-papers.md#11-edge-computing-vision-and-challenges); [Jain et al., 2020](./research-papers.md#43-spatula-efficient-cross-camera-video-analytics-on-large-camera-networks)).
- **Heterogeneous Everyday Compute:** Research teams and real-world edge deployments rarely operate uniform server racks. Commodity laptops vary widely in CPU cores, RAM, thermal throttling, battery/power profiles, and optional GPUs. Static allocation overloads weaker nodes while leaving stronger nodes underutilized.
- **Unreliable Wireless Links:** LAN/Wi-Fi links experience jitter, packet loss, and temporary partitions. Workers must survive brief control-plane isolation without dropping video analytics and reconcile state cleanly upon reconnection.
- **Software-First Reproducibility:** Requiring specialized embedded boards or physical CCTV rigs creates deployment friction. Emulating camera feeds over synchronized multi-camera benchmarks (`CityFlowV2`, `MMPTrack`, `Wildtrack`) across standard laptops keeps experiments reproducible and accessible.

---

## 3. Research Gap (Supported by Literature)

Existing literature addresses facets of this problem in isolation, leaving an integration gap for lightweight, fault-tolerant multi-camera edge clusters:

| Research Area | Representative Literature | What Existing Work Solves | Remaining Gap Addressed by ORBIT-EDGE X |
|---|---|---|---|
| **Hierarchical Edge Frameworks** | Mobile Fog ([Hong et al., 2013](./research-papers.md#13-mobile-fog-a-programming-model-for-large-scale-applications-on-the-internet-of-things)), Cloudlets ([Satyanarayanan, 2017](./research-papers.md#12-the-emergence-of-edge-computing)) | Multi-tier offloading abstractions and proximity compute placement | Rarely integrates end-to-end cross-camera tracking state synchronization with consensus-backed Head failover |
| **Adaptive Video Analytics** | VideoStorm ([Zhang et al., 2017](./research-papers.md#41-live-video-analytics-at-scale-with-approximation-and-delay-tolerance-videostorm)), Chameleon ([Jiang et al., 2018](./research-papers.md#42-chameleon-scalable-adaptation-of-video-analytics)), Reducto ([Li et al., 2020](./research-papers.md#83-reducto-on-camera-filtering-for-resource-efficient-real-time-video-analytics)) | Quality–latency configuration profiling and frame filtering on edge/cluster nodes | Typically assumes stable connectivity and fixed coordinator availability; focuses less on heterogeneous laptop failures |
| **Cross-Camera Video Analytics** | Spatula ([Jain et al., 2020](./research-papers.md#43-spatula-efficient-cross-camera-video-analytics-on-large-camera-networks)), CityFlow ([Tang et al., 2019](./research-papers.md#63-cityflow-a-city-scale-benchmark-for-multi-target-multi-camera-vehicle-tracking-and-re-identification)) | Spatial-temporal pruning for cross-camera matching | Usually evaluated offline or on stable infrastructure without dynamic task migration or disconnected buffering |
| **Predictive Resource Management** | Resource Central ([Cortez et al., 2017](./research-papers.md#31-resource-central-understanding-and-predicting-workloads-for-improved-resource-management-in-large-cloud-platforms)), Edge Scheduling Survey ([Luo et al., 2021](./research-papers.md#21-resource-scheduling-in-edge-computing-a-survey)) | ML-based CPU/load forecasting and offloading cost models | Seldom co-designed with video tracking quality metrics (`HOTA`, `IDF1`) and adaptive inference knobs |
| **Migration & Consensus** | Live Edge Migration ([Machen et al., 2018](./research-papers.md#91-live-service-migration-in-mobile-edge-clouds)), Raft ([Ongaro & Ousterhout, 2014](./research-papers.md#71-in-search-of-an-understandable-consensus-algorithm-raft)) | Container/VM handoff and quorum-based leader election | Full VM/container migration is heavy for Wi-Fi laptops; application-level tracklet checkpointing is underexplored |

---

## 4. Research Objectives

1. **RO1 — Hierarchical Multi-Laptop Cluster:** Design and implement a software-based Head/Worker edge computing architecture connecting heterogeneous laptops over LAN/Wi-Fi.
2. **RO2 — Predictive Resource Intelligence:** Monitor live CPU, RAM, GPU (when available), queue depth, and network metrics to forecast short-horizon resource pressure before saturation occurs.
3. **RO3 — Resource- & Network-Aware Scheduling:** Formulate adaptive task scheduling and checkpointed workload migration balancing compute latency, migration overhead, and network conditions.
4. **RO4 — Collaborative Multi-Camera Tracking:** Perform local detection (`YOLO`) and single-camera tracking (`ByteTrack`) on Workers, exchanging compact trajectory and `OSNet` Re-ID metadata for global cross-camera identity association.
5. **RO5 — Adaptive Inference:** Dynamically tune inference parameters (resolution, frame stride, model size) under load while quantifying tracking-quality degradation (`HOTA`, `IDF1`).
6. **RO6 — Connectivity-Aware Synchronization:** Enable uninterrupted local Worker execution during network outages using persistent SQLite buffers and idempotent post-reconnect reconciliation.
7. **RO7 — Fault-Tolerant Control Plane:** Recover tasks after Worker failure and support quorum-based Standby Head election (`etcd`/Raft) upon primary Head failure without split-brain execution.
8. **RO8 — Collaborative Model Partitioning (Extended):** Evaluate when layer-level DNN partitioning between peer Workers outperforms local execution or whole-task offloading.
9. **RO9 — Rigorous Comparative Evaluation:** Benchmark the complete framework against centralized, independent-edge, static, and reactive baselines under controlled workloads and network impairments.

---

## 5. Research Questions

- **RQ1 (Communication & Latency):** To what extent does local Worker inference with compact metadata exchange reduce LAN bandwidth and end-to-end analytics latency compared with centralized raw-video streaming across heterogeneous laptops?
- **RQ2 (Predictive vs. Reactive Scheduling):** Does short-horizon resource prediction (`scikit-learn`/tree models) reduce deadline misses, queue spikes, and task thrashing compared with static and purely reactive threshold schedulers?
- **RQ3 (Adaptive Inference Trade-offs):** Which combinations of resolution scaling, frame skipping, and lightweight Re-ID frequency maximize FPS under CPU pressure while preserving acceptable `HOTA` and `IDF1` scores?
- **RQ4 (Resilience Overhead):** What are the task interruption, duplicate-work, and state-reconciliation overheads during Worker crashes, temporary Wi-Fi disconnections, and quorum-based Head Node failover?
- **RQ5 (Partitioning Feasibility):** Under what LAN bandwidth and Worker CPU/GPU ratios does layer-level collaborative model execution outperform local adaptive inference?

---

## 6. Proposed System Contributions

> **Label:** All items below are **Proposed Contributions** to be built and empirically tested.

1. **Unified Hierarchical Edge Orchestrator (`Head + Worker`):** Clean separation between a fault-tolerant control plane and autonomous local Worker execution suitable for heterogeneous commodity laptops.
2. **Quality- & Resource-Aware Video Scheduler:** Scheduler integrating live/predicted laptop telemetry, network RTT/bandwidth estimates, and migration hysteresis with adaptive inference controls.
3. **Four-Stage Collaborative Tracking Pipeline:** Strict decoupling of object detection, single-camera tracking (`ByteTrack`), selective Re-ID embedding (`OSNet`), and topology-constrained global association.
4. **Checkpoint-Driven Recovery & Disconnected Buffering:** Lightweight application-level task checkpoints and SQLite WAL event logs avoiding heavy VM migration while preserving tracking continuity across transient partitions.
5. **Reproducible Multi-Laptop Benchmarking Harness:** Controlled network impairment (`tc/netem`, `Toxiproxy`) and workload replay suite measuring systems metrics (`FPS`, latency, bytes, CPU/RAM) alongside CV metrics (`HOTA`, `IDF1`, `MOTA`).

---

## 7. Proposed Methodology

ORBIT-EDGE X follows an **incremental, baseline-first engineering and research methodology**:

1. **Stage 1 — Core Distributed Execution (MVP):** Implement Worker registration, heartbeat monitoring, local `OpenCV + YOLO/ONNX + ByteTrack` pipelines, SQLite local buffering, FastAPI/gRPC communication, and a basic heuristic Head scheduler plus React monitoring UI.
2. **Stage 2 — Cross-Camera Intelligence:** Add selective `OSNet` embedding extraction and spatio-temporal global identity matching at the Head Node using `CityFlowV2` / `MMPTrack` / `Wildtrack` camera topologies.
3. **Stage 3 — Predictive & Adaptive Orchestration:** Collect telemetry logs from Stage 1–2 runs to train supervised load predictors (`scikit-learn` / `XGBoost`), add hysteresis-guarded checkpointed task migration, and enable adaptive resolution/frame-stride policies.
4. **Stage 4 — High-Availability Control Plane:** Integrate `etcd`-backed replicated cluster state and lease-based Standby Head failover across 3+ laptops.
5. **Stage 5 — Optional Research Extensions:** Only after Stages 1–4 are verified against baselines, evaluate `OR-Tools` batch optimization, `Gymnasium`/`Stable-Baselines3` RL scheduling, and `Neurosurgeon`-style layer partitioning as isolated comparative experiments.

---

## 8. System Architecture Overview

ORBIT-EDGE X separates the cluster into a **Control Plane** (node membership, heartbeats, telemetry aggregation, scheduling, leader election) and a **Data Plane** (local video decoding, detection/tracking, compact metadata exchange, buffered synchronization). For full component diagrams, sequence flows, and failure assumptions, see [`docs/architecture.md`](./architecture.md).

---

## 9. Baseline Approaches

Every proposed capability will be evaluated against progressively stronger baselines (detailed in [`docs/experiments.md`](./experiments.md)):

| Baseline / Variant | Description | Purpose of Comparison |
|---|---|---|
| **Baseline 1: Centralized Processing** | All camera streams transmitted over LAN to one Head/server laptop running detection, tracking, and association. | Quantifies raw-video bandwidth bottleneck and single-node compute saturation. |
| **Baseline 2: Independent Local Processing** | Each Worker processes its assigned camera independently with no Head scheduling, migration, or cross-camera metadata sharing. | Isolates gains from global identity association and collaborative load balancing. |
| **Baseline 3: Static Hierarchical Scheduling** | Head assigns cameras/tasks via static mapping or round-robin without reading CPU/RAM/network telemetry. | Demonstrates why heterogeneity-blind placement underperforms on mixed laptops. |
| **Baseline 4: Reactive Resource-Aware Scheduling** | Head schedules using current `psutil`/NVML metrics and queue depth, without prediction or adaptive inference. | Isolates the marginal value of resource forecasting and adaptive inference knobs. |
| **Proposed: ORBIT-EDGE X** | Full predictive scheduling, adaptive inference, checkpointed migration, offline buffering, and fault recovery. | Evaluates end-to-end latency, tracking accuracy, resource balance, and resilience. |

---

## 10. Evaluation Methodology

Experiments will use controlled multi-laptop testbeds replaying standardized single-camera (`MOT17`, `MOT20`) and multi-camera (`CityFlowV2`, `MMPTrack`, `Wildtrack`) datasets under deterministic network conditions (`normal LAN`, `added latency`, `bandwidth cap`, `packet loss`, `short/long disconnection`, `Worker kill`, `Head kill`). Both systems metrics (end-to-end latency, FPS, bandwidth bytes, CPU/RAM/GPU utilization, recovery time) and vision metrics (`HOTA`, `IDF1`, `MOTA`, ID switches) will be logged per run with pinned commit hashes, seeds, and hardware profiles. See [`docs/experiments.md`](./experiments.md) for the complete experiment matrix.

---

## 11. Expected Outcomes

*(These are target outcomes to be empirically tested—not pre-claimed results.)*

- Empirical characterization of the bandwidth-vs-accuracy trade-off between centralized streaming and edge-extracted tracklet metadata on wireless LANs.
- Demonstrated reduction in deadline misses and tail latency on heterogeneous laptops using predictive + adaptive orchestration over static/centralized baselines (subject to validation measurements).
- Verified cross-camera identity continuity (`IDF1`, `HOTA`) under constrained bandwidth and partial frame/resolution adaptation.
- Measured recovery-time bounds for Worker task reassignment, post-outage SQLite synchronization, and quorum-safe Head failover.
- An open, reproducible documentation and software foundation enabling future extensions in RL scheduling or DNN partitioning.
