# Experimental Evaluation Plan

> **Status:** Planned Evaluation Protocol. No experimental runs have been executed yet. All metrics below define what will be measured once the corresponding modules are implemented.

---

## 1. Experiment Matrix Overview

Each experiment tests a specific architectural hypothesis and maps directly to ORBIT-EDGE X's core project goals and research objectives ([`docs/research.md`](./research.md)).

| ID | Experiment Name | System Configurations Compared | Controlled Conditions | Primary Objectives Validated |
|---|---|---|---|---|
| **EXP-1** | **Centralized vs. Distributed Edge Processing** | Baseline 1 (Centralized) vs. Baseline 2 (Independent Workers) vs. Proposed Core | 2–4 synchronized camera feeds over Wi-Fi/LAN; measure raw stream vs metadata traffic | Bandwidth reduction, cloud/central independence, end-to-end latency |
| **EXP-2** | **Static vs. Resource-Aware Scheduling** | Baseline 2 (Independent) vs. Baseline 3 (Static/Round-Robin) vs. Baseline 4 (Reactive Resource-Aware) | Heterogeneous laptops (e.g., strong GPU/CPU laptop + constrained CPU-only laptop) + synthetic CPU load | Efficient use of heterogeneous laptops, load balance, makespan |
| **EXP-3** | **Predictive vs. Reactive Scheduling** | Baseline 4 (Reactive) vs. Proposed (Predictive `scikit-learn` / `XGBoost` scheduler) | Bursty crowd density (`MOT20` / variable object counts) causing periodic load spikes | Proactive overload avoidance, deadline success rate, reduced thrashing |
| **EXP-4** | **Adaptive Inference Trade-Offs** | Fixed high-res/high-FPS vs. Adaptive resolution, frame stride, and selective Re-ID | Varying CPU caps / multi-stream load on a Worker laptop | FPS vs. tracking quality (`HOTA`, `IDF1`, `MOTA`) Pareto characterization |
| **EXP-5** | **Collaborative Cross-Camera Tracking** | Independent Workers (no metadata sharing) vs. ORBIT-EDGE X Global ID Engine | Synchronized multi-camera scenes (`CityFlowV2` / `MMPTrack` / `Wildtrack`) | Cross-camera `IDF1`, global ID switches, metadata byte overhead |
| **EXP-6** | **Worker & Head Node Failure Recovery** | Single Worker crash (`kill -9`) and Primary Head crash (in $\ge 3$-node `etcd` cluster) | Controlled process termination mid-stream with active tasks | Fault tolerance, task recovery time, duplicate/lost work, failover time |
| **EXP-7** | **Network Impairment & Disconnected Sync** | Baseline vs. ORBIT-EDGE X SQLite WAL buffering under latency, caps, packet loss, and partition | `tc/netem` (Linux) or `Toxiproxy` (cross-platform) fault injection matrix | Local survivability during Wi-Fi drops, sync backlog reconciliation |
| **EXP-8** | **Horizontal Scalability** | 1 Worker vs. 2 Workers vs. 3+ Workers handling growing camera count | Adding camera streams proportionally across added Worker laptops | Near-linear throughput scaling, Head control-plane overhead |
| **EXP-9** | **Optional Extensions (Partitioning / RL)** | Whole-task execution vs. Layer partitioning (`Neurosurgeon`-style) / RL vs. Predictive heuristic | Controlled bandwidth caps and heterogeneous CPU/GPU peers | Evaluates whether advanced extensions justify their complexity |

---

## 2. System Configurations & Baselines

1. **Baseline 1 — Centralized Video Processing:** All camera feeds stream over LAN to one central laptop running detection, tracking, and cross-camera matching.
2. **Baseline 2 — Independent Worker Processing:** Each Worker processes its local camera feed independently with no Head orchestration, migration, or cross-camera metadata sharing.
3. **Baseline 3 — Static Hierarchical Scheduling:** Head Node assigns cameras/tasks statically or via round-robin without inspecting Worker CPU/RAM/network telemetry.
4. **Baseline 4 — Reactive Resource-Aware Scheduling:** Head Node schedules using live `psutil`/NVML metrics and queue lengths, without load forecasting or adaptive inference.
5. **Proposed — ORBIT-EDGE X:** Full predictive scheduling, adaptive inference, checkpointed migration, local SQLite WAL buffering, cross-camera metadata association, and fault recovery.

---

## 3. Controlled Network Impairment Matrix (EXP-7)

Using **Linux `tc/netem`** or cross-platform **Toxiproxy** (verified by **`iperf3`** and **`Wireshark`** before runs), test every primary configuration across deterministic network profiles:

| Profile | Added RTT Latency | Bandwidth Cap | Packet Loss | Disconnection Pattern |
|---|---|---|---|---|
| **N0 — Baseline LAN** | 0 ms (native LAN/Wi-Fi) | Uncapped | 0% | Continuous |
| **N1 — Mild Wireless Degradation** | +40 ms (jitter ±10 ms) | 20 Mbps | 0.5% | Continuous |
| **N2 — Congested Edge Link** | +120 ms (jitter ±30 ms) | 5 Mbps | 2% | Continuous |
| **N3 — Short Control-Plane Outage** | Baseline | Baseline | 0% | 15 s complete Head–Worker drop, then restore |
| **N4 — Extended Partition** | Baseline | Baseline | 0% | 60 s complete Head–Worker drop, then restore |

---

## 4. Evaluation Metrics and Measurement Definitions

| Category | Metric | Definition & Tooling | Experiment Scope |
|---|---|---|---|
| **End-to-End Latency** | Frame-to-event latency ($p_{50}, p_{95}, p_{99}$ in ms) | Timestamp delta from frame ingestion/replay to emitted local or global track event | EXP-1, EXP-2, EXP-3, EXP-7 |
| **Throughput** | Processed FPS & Cluster FPS | Frames processed per second per Worker and aggregated across cluster | EXP-1, EXP-2, EXP-4, EXP-8 |
| **Network Bandwidth** | Total & per-second bytes transferred (Mbps / MB) | Measured via `psutil` NIC counters, gRPC byte counters, and `Wireshark` | EXP-1, EXP-5, EXP-7 |
| **Compute Resources** | CPU %, RAM (MB / %), GPU % & VRAM (optional) | Sampled at 1 Hz via `psutil` and `nvidia-ml-py` (only on NVIDIA-equipped laptops) | EXP-1, EXP-2, EXP-3, EXP-4, EXP-8 |
| **Scheduling & Load** | Task completion time, makespan, queue delay, deadline miss rate, load imbalance (CV of CPU%) | Logged by Head Scheduler against configured per-frame/task latency deadlines | EXP-2, EXP-3, EXP-8 |
| **Migration & Fault Recovery** | Migration downtime (ms), state transfer bytes, Worker recovery time, Head failover time, duplicate/lost track events | Measured from fault injection timestamp to steady-state resumption on healthy node | EXP-6 |
| **Synchronization** | SQLite backlog size (events/bytes), reconciliation duration (s), duplicate rejection count | Logged by Worker outbox & Head idempotent ingest handler after N3/N4 reconnect | EXP-7 |
| **Tracking Accuracy** | **HOTA**, **IDF1**, **MOTA**, ID switches (`IDSW`) | Evaluated offline using `TrackEval` against `MOT17`/`MOT20` (1-cam) and `CityFlowV2`/`MMPTrack`/`Wildtrack` (cross-cam) | EXP-4, EXP-5 |
| **Energy Consumption** | Watts / Joules per frame *(Optional — only where measurable)* | Recorded **only** on laptops exposing reliable battery discharge or RAPL/NVML power sensors; omitted rather than estimated if unavailable | EXP-1, EXP-4 *(Optional)* |

---

## 5. Mapping Experiments to Project Benefits

To ensure every claimed benefit of edge computing is tested empirically rather than assumed:
1. **Processing near the source & reducing raw video transmission:** Proven by **EXP-1** and **EXP-5** comparing Baseline 1 network Mbps against ORBIT-EDGE X metadata Mbps.
2. **Reducing central server dependency:** Proven by **EXP-1** (Head CPU utilization stays low vs centralized server saturation) and **EXP-7** (Workers continue local tracking during N3/N4 outages).
3. **Improving responsiveness:** Proven by **EXP-1**, **EXP-2**, and **EXP-3** via lower $p_{95}$ end-to-end latency and higher deadline success rates.
4. **Using heterogeneous laptop resources efficiently:** Proven by **EXP-2** and **EXP-4** demonstrating reduced load imbalance and preserved FPS on weaker laptops.
5. **Continuing useful work despite failures:** Proven by **EXP-6** and **EXP-7** measuring bounded recovery times, zero silent event loss, and safe quorum Head failover.
6. **Horizontal scalability:** Proven by **EXP-8** measuring cluster FPS and Head overhead as Worker nodes scale from 1 to 3+ laptops.

---

## 6. Reproducibility Checklist

Every recorded experiment artifact stored locally under `experiments/` (raw large logs/videos excluded from Git per `.gitignore`) must capture a run manifest containing:
- Git commit SHA (`git rev-parse HEAD`) and dirty-tree status.
- Hardware/OS profile of every laptop (CPU model, core count, RAM, optional GPU, OS version, Python version).
- Exact dataset name, version, license, and selected camera/sequence IDs.
- Model weights identifier, precision/runtime (`PyTorch` vs `ONNX Runtime`), and adaptive-inference parameters.
- Network profile (`iperf3` baseline + exact `tc/netem` or `Toxiproxy` configuration).
- Random seeds and configuration file snapshot.
