# ORBIT-EDGE X

### An Intelligent Self-Organizing Hierarchical Edge Computing Framework for Predictive Resource Orchestration, Collaborative Multi-Camera Intelligence, and Fault-Tolerant Execution

> **Project Type:** Distributed Edge Computing & Computer Vision  
> **Deployment Model:** Software-based, multi-laptop LAN/Wi-Fi cluster (no specialized IoT hardware required)  
> **Primary Demonstration:** Collaborative multi-camera video analytics  
> **Project Status:** **Foundation / Documentation Stage** *(Architecture and research design documented; application source modules are not yet implemented.)*

---

## 1. Project Overview & Problem Being Solved

Centralized video analytics pipelines continuously stream raw video feeds to a single cloud or central server, saturating local wireless networks, introducing high latency, and creating a single point of failure. Conversely, completely isolated edge devices cannot share idle compute across heterogeneous machines or maintain global object identities across multiple camera views.

**ORBIT-EDGE X** is a software-based hierarchical edge computing platform that organizes multiple heterogeneous laptops over a local LAN/Wi-Fi network into a self-managing cluster:

- **Head Edge Node:** Coordinates cluster membership, heartbeats, resource monitoring, predictive load assessment, task scheduling, workload migration, global cross-camera identity association, and dashboard APIs.
- **Worker Edge Nodes:** Perform local video decoding, AI object detection, single-camera tracking, selective appearance feature extraction, and persistent event buffering close to each data source.
- **Fault-Tolerant Collaboration:** Workers exchange compact tracking metadata instead of raw video, survive temporary LAN disconnections using local SQLite buffers, recover from Worker crashes via checkpointed task reassignment, and support quorum-based Head failover as an advanced extension.

---

## 2. Key Features (Planned)

- **Multi-Laptop Hierarchical Cluster:** Automatic node registration, capability profiling, and heartbeat lease monitoring over standard LAN/Wi-Fi.
- **Local Edge AI Pipeline:** Decoupled object detection (`YOLO` / `YOLOX` via `ONNX Runtime` or `PyTorch`), local tracking (`ByteTrack`), and selective Re-ID (`OSNet`).
- **Collaborative Cross-Camera Intelligence:** Spatio-temporal global identity association using compact tracklet metadata and embeddings without streaming raw video.
- **Predictive & Resource-Aware Scheduling:** Real-time `psutil` / optional `nvidia-ml-py` telemetry feeding heuristic scheduling first, followed by short-horizon `scikit-learn` load forecasting.
- **Adaptive Inference:** Dynamic adjustment of input resolution, frame stride, and model size under resource pressure while tracking `HOTA` / `IDF1` quality impact.
- **Connectivity-Aware Buffering & Checkpointed Recovery:** SQLite WAL local buffering during disconnections, idempotent reconciliation on reconnect, and application-level task checkpoints.
- **Fault-Tolerant Control Plane (Extension):** Replicated control-plane state and quorum leader election via `etcd` (Raft) in $\ge 3$-node clusters.
- **Cluster Digital Twin Dashboard:** Live React + TypeScript + Vite web interface visualizing cluster topology, resource telemetry, camera assignments, global tracks, and recovery events.

---

## 3. Architecture Overview

```mermaid
flowchart TB
    UI["Web Dashboard (React + TypeScript + Vite)"]
    HEAD["Primary Head Edge Node\nOrchestrator, Predictor, Scheduler & Global ID Engine"]
    B["Worker Edge Node 1\nCamera 1 Inference + SQLite Buffer"]
    C["Worker Edge Node 2\nCamera 2 Inference + SQLite Buffer"]
    D["Worker Edge Node 3 (Standby Head Candidate)\nCamera 3 Inference + SQLite Buffer"]
    ETCD["Replicated Control State\n(Optional etcd / Raft Quorum)"]

    UI <-->|REST / WebSockets| HEAD
    HEAD <-->|gRPC Control & Telemetry| B
    HEAD <-->|gRPC Control & Telemetry| C
    HEAD <-->|gRPC Control & Telemetry| D
    B <-.->|Compact Metadata| C
    C <-.->|Compact Metadata| D
    HEAD <-->|Optional Failover| ETCD
```

Pre-recorded streams from multi-camera benchmarks (`CityFlowV2`, `MMPTrack`, `Wildtrack`) are replayed as local camera feeds across laptops so the team can benchmark distributed edge intelligence without purchasing physical CCTV hardware or embedded boards. See [`docs/architecture.md`](./docs/architecture.md) for detailed control-plane/data-plane flows, task lifecycles, and failure models.

---

## 4. Technology Stack Summary

| Layer | Core / Recommended Technologies | Reference |
|---|---|---|
| **Control Plane & APIs** | Python 3.11+, FastAPI, Pydantic, gRPC, WebSockets (`MQTT`/Mosquitto optional) | [`docs/resources.md`](./docs/resources.md#3-backend-and-communication) |
| **Computer Vision & AI** | PyTorch, ONNX Runtime, OpenCV, Ultralytics YOLO (or YOLOX), ByteTrack, Torchreid/OSNet | [`docs/resources.md`](./docs/resources.md#4-computer-vision-and-ai) |
| **Telemetry & Scheduling** | psutil, nvidia-ml-py (optional), SciPy, Scikit-learn (`XGBoost`, `OR-Tools`, `SB3` later) | [`docs/resources.md`](./docs/resources.md#5-scheduling-and-optimization) |
| **Persistence & State** | SQLite (WAL local buffer), PostgreSQL (Head history), `etcd` (optional Head failover) | [`docs/resources.md`](./docs/resources.md#6-databases-and-caching) |
| **Dashboard & Metrics** | React, TypeScript, Vite, Recharts, Prometheus, Plotly | [`docs/resources.md`](./docs/resources.md#7-frontend-and-dashboard) |
| **Testing & Impairment** | pytest, Ruff, Toxiproxy, Linux `tc/netem`, `iperf3`, Docker Compose | [`docs/resources.md`](./docs/resources.md#10-testing-and-benchmarking) |

*(Full catalog with official URLs, priority tiers, licenses, and setup instructions: [`docs/resources.md`](./docs/resources.md).)*

---

## 5. Planned Project Modules

1. **Cluster Membership & Heartbeat Service** (`Head` & `Worker` registration, leases, capability profiles)
2. **Telemetry Collector & Predictive Resource Monitor** (`psutil`/NVML sampling, short-horizon pressure forecasting)
3. **Intelligent Task Scheduler & Migration Coordinator** (weighted heuristic -> predictive placement + checkpoints)
4. **Worker Video Analytics Engine** (`OpenCV` -> `YOLO`/`ONNX` -> `ByteTrack` -> selective `OSNet`)
5. **Global Cross-Camera Identity Engine** (topology-constrained tracklet matching & uncertainty preservation)
6. **Adaptive Inference Controller** (resolution, frame stride, and model-size adaptation)
7. **Connectivity-Aware Outbox & Sync Manager** (SQLite WAL buffering + idempotent replay)
8. **Fault-Tolerant Consensus Module** (optional `etcd`/Raft Standby Head promotion)
9. **Digital Twin Web Dashboard** (React + TypeScript + FastAPI WebSockets)
10. **Evaluation & Network Impairment Harness** (`TrackEval`, `tc/netem`, `Toxiproxy`, experiment runner)

---

## 6. Development Roadmap

| Phase | Milestone | Scope |
|---|---|---|
| **Phase 0 (Current)** | **Foundation & Architecture** | Repository governance, verified resource/dataset/paper catalogues, architecture & experiment specs |
| **Phase 1 (MVP)** | **Core Head/Worker Cluster** | Node registration, heartbeats, local `YOLO + ByteTrack` execution, gRPC/FastAPI comms, basic heuristic scheduler, SQLite buffering |
| **Phase 2** | **Collaborative Tracking & Dashboard** | Selective `OSNet` Re-ID, Head global ID association (`CityFlowV2`/`MMPTrack`), live React Digital Twin UI |
| **Phase 3** | **Predictive & Adaptive Orchestration** | `scikit-learn` load prediction, adaptive resolution/FPS policies, checkpointed task migration, `tc/netem`/`Toxiproxy` testing |
| **Phase 4** | **Fault-Tolerant Control Plane** | `etcd` replicated control state and quorum-based Standby Head failover across 3+ laptops |
| **Phase 5 (Research)** | **Comparative Evaluation & Extensions** | Full EXP-1..EXP-9 benchmark runs, optional `OR-Tools`/RL scheduling or layer partitioning experiments |

---

## 7. Documentation Index

| Document | Purpose |
|---|---|
| [`docs/architecture.md`](./docs/architecture.md) | System architecture, Head/Worker responsibilities, Mermaid diagrams, task lifecycle, fault recovery |
| [`docs/research.md`](./docs/research.md) | Problem statement, literature gap, research objectives, hypotheses, baselines, methodology |
| [`docs/resources.md`](./docs/resources.md) | Verified technical resource catalogue with official URLs, priorities, licenses, and setup notes |
| [`docs/datasets.md`](./docs/datasets.md) | Verified dataset catalogue (`CityFlowV2`, `MMPTrack`, `Wildtrack`, `MOT17`, `MOT20`, `DanceTrack`), licensing, prep |
| [`docs/research-papers.md`](./docs/research-papers.md) | Curated academic literature grouped across 9 core research topics with DOIs and relevance |
| [`docs/experiments.md`](./docs/experiments.md) | Controlled evaluation matrix, baselines, network impairment profiles, and metrics (`HOTA`, `IDF1`, latency) |
| [`docs/repository-workflow.md`](./docs/repository-workflow.md) | Branching strategy, PR rules, releases, and data handling policies |
| [`datasets/README.md`](./datasets/README.md) | Quick-start rules for local dataset storage outside Git |
| [`models/README.md`](./models/README.md) | Quick-start rules for local pretrained weights and license checks |
| [`CONTRIBUTING.md`](./CONTRIBUTING.md) | Engineering standards, commit conventions, and PR checklist |
| [`SECURITY.md`](./SECURITY.md) | Prototype security boundaries and reporting guidelines |

---

## 8. Setup & Implementation Status

- **Implementation Status:** Foundation stage only. No Python runtime modules (`src/`), frontend packages, or automated `pytest` suites exist in the repository yet.
- **Configured Repository Infrastructure:**
  - Environment configuration template: [`.env.example`](./.env.example)
  - Binary/data exclusion rules: [`.gitignore`](./.gitignore)
  - CI linting workflow (Python 3.11 + `Ruff`): [`.github/workflows/python-ci.yml`](./.github/workflows/python-ci.yml)
  - Issue & PR templates under [`.github/`](./.github/)
- **Next Step for Contributors:** Follow the development roadmap starting with Phase 1 (Head/Worker skeleton and local single-camera `MOT17` inference verification).
