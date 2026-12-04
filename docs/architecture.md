# ORBIT-EDGE X System Architecture

> **Document Status:** Living Architecture Design (Proposed / Pre-Implementation). Components are labeled **Core (MVP)**, **Recommended**, or **Optional / Extension** to guide incremental development across a multi-laptop team.

---

## 1. Architectural Overview

ORBIT-EDGE X is a **software-based hierarchical edge computing framework** built to run across ordinary laptops connected over a local Wi-Fi or Ethernet LAN. No physical IoT boards, external sensors, or hardware CCTV rigs are required; pre-recorded multi-camera datasets are replayed locally as simulated camera streams.

The architecture cleanly separates:
- **Control Plane:** Cluster membership, node discovery, heartbeats, telemetry ingestion, predictive resource monitoring, task scheduling, workload migration coordination, and quorum-based Head failover.
- **Data Plane:** Local video stream decoding, object detection, single-camera tracking, selective Re-ID feature extraction, compact metadata exchange, local SQLite event buffering, and post-disconnection synchronization.

```mermaid
flowchart TB
    subgraph Dashboard["Presentation Layer (Core)"]
        UI["React + TypeScript + Vite Dashboard\n(Cluster Digital Twin & Live Telemetry)"]
    end

    subgraph ControlPlane["Control Plane — Primary Head Edge Node"]
        API["FastAPI Gateway + WebSocket Server"]
        REG["Node Registry & Lease / Heartbeat Manager"]
        PRED["Resource Monitor & Load Predictor\n(Heuristic -> Scikit-learn)"]
        SCHED["Intelligent Task Scheduler & Migration Coordinator"]
        GID["Global Identity & Cross-Camera Assoc. Engine"]
        DB[("PostgreSQL / SQLite\nCluster & Track History")]
        ETCD["etcd / Raft State Store\n(Optional Failover Phase)"]
    end

    subgraph DataPlane["Data Plane — Worker Edge Nodes (Laptops)"]
        W1["Worker Node 1\nLocal Inference + ByteTrack + OSNet\nSQLite WAL Buffer"]
        W2["Worker Node 2\nLocal Inference + ByteTrack + OSNet\nSQLite WAL Buffer"]
        W3["Worker Node 3 (Standby Head Candidate)\nLocal Inference + ByteTrack + OSNet\nSQLite WAL Buffer"]
    end

    UI <-->|HTTPS / WebSockets| API
    API --- REG
    API --- SCHED
    REG --- PRED
    PRED --> SCHED
    SCHED --- GID
    GID --> DB
    REG <-->|Optional Consensus| ETCD

    W1 <-->|gRPC + TLS/JWT\nHeartbeats, Telemetry, Tasks, Metadata| API
    W2 <-->|gRPC + TLS/JWT\nHeartbeats, Telemetry, Tasks, Metadata| API
    W3 <-->|gRPC + TLS/JWT\nHeartbeats, Telemetry, Tasks, Metadata| API
    W1 <-.->|Optional MQTT / Direct Peer Sync| W2
    W2 <-.->|Optional MQTT / Direct Peer Sync| W3
```

---

## 2. Node Roles and Responsibilities

### 2.1 Head Edge Node Responsibilities

The Head Edge Node orchestrates the cluster and maintains global visibility without acting as a centralized raw-video bottleneck:

1. **Cluster Membership & Discovery (Core):** Registers Worker Nodes with static capability profiles (CPU cores, total RAM, GPU availability/VRAM, OS, initial camera assignments) and issues short-lived authentication tokens (`PyJWT`).
2. **Heartbeat & Lease Monitoring (Core):** Tracks periodic Worker heartbeats (`NODE_HEARTBEAT_INTERVAL_SECONDS=3`, `NODE_HEARTBEAT_TIMEOUT_SECONDS=12` per [`.env.example`](../.env.example)), marking unresponsive nodes as `SUSPECT` and then `OFFLINE`.
3. **Resource Aggregation & Prediction (Core -> Recommended):** Collects CPU, RAM, GPU, queue length, FPS, and network RTT telemetry; computes moving baselines (MVP) and short-horizon load forecasts (`scikit-learn` / `XGBoost` in Phase 2).
4. **Task Scheduling & Adaptive Policy Control (Core):** Assigns camera streams and compute tasks to Workers, issues adaptive-inference hints (resolution, frame stride, model variant), and initiates checkpointed task migrations when a Worker approaches saturation.
5. **Global Cross-Camera Identity Management (Core):** Receives compact tracklet summaries and `OSNet` embeddings from Workers, prunes candidate matches using camera topology and travel-time bounds, and maintains global track IDs while keeping ambiguous matches marked `UNCERTAIN`.
6. **Dashboard & Observability APIs (Core):** Streams live cluster state over FastAPI WebSockets to the React UI and exposes `/metrics` for Prometheus scraping.
7. **Control-Plane Replication (Optional Extension):** Replicates critical cluster state (active leases, camera-to-worker assignments, epoch/term numbers) to Standby Head Candidates via `etcd`.

### 2.2 Worker Edge Node Responsibilities

Each Worker Edge Node operates as an autonomous edge processor close to its assigned video source:

1. **Local Video Ingestion & Processing (Core):** Decodes its assigned camera feed (`OpenCV`), applies Head-configured adaptive scaling/frame stride, and runs detection (`YOLO`/`YOLOX` via `ONNX Runtime` or `PyTorch`) plus local tracking (`ByteTrack`).
2. **Selective Re-ID Feature Extraction (Core):** Extracts compact appearance embeddings (`OSNet`) only on track creation, periodic intervals, or exit zones rather than every bounding box on every frame.
3. **Telemetry Reporting & Heartbeats (Core):** Samples host metrics via `psutil` (and `nvidia-ml-py` where an NVIDIA GPU is present) alongside local queue depth and inference latency, reporting them to the Head Node.
4. **Connectivity-Aware Local Buffering (Core):** Persists tracking events, embeddings, and task checkpoints in a local SQLite WAL database. If the Head Node becomes unreachable, the Worker **continues local detection and tracking safely** and queues outbound metadata for idempotent replay upon reconnection.
5. **Checkpointed Task Migration Participation (Recommended):** Periodically saves lightweight task checkpoints (stream frame offset, active Kalman/ByteTrack state, pending tracklets) so another Worker can resume processing if the task is reassigned.
6. **Standby Head Eligibility (Optional Extension):** Designated capable Workers can participate in `etcd`/Raft quorum and promote to Head Node if the primary Head fails.

---

## 3. Communication Architecture

| Channel | Protocol | Direction | Payload & Characteristics | Priority |
|---|---|---|---|---|
| **Control & Task Plane** | `gRPC` (HTTP/2 + Protobuf) | Head <-> Worker | Node registration, task assignment, adaptive inference config, migration commands, checkpoint handoff | **Core** |
| **Heartbeats & Telemetry** | `gRPC` streaming / FastAPI REST | Worker -> Head | Periodic liveness pings, `psutil`/NVML resource metrics, queue depth, FPS | **Core** |
| **Compact Tracking Metadata** | `gRPC` (or `MQTT` QoS 1) | Worker -> Head (and optional peer pub/sub) | Tracklet IDs, timestamps, bounding boxes, velocity, L2-normalized `OSNet` embeddings (~2 KB vs multi-MB raw frames) | **Core** |
| **Dashboard Feed** | `WebSockets` + `FastAPI` REST | Head <-> Browser UI | Live cluster topology, node resource gauges, tracking overlays, fault/recovery events | **Core** |
| **Metrics Scraping** | HTTP `/metrics` | Prometheus -> Nodes | Time-series counters/histograms for experiment logging | **Recommended** |

---

## 4. Task Lifecycle and Checkpointed Migration

Every video-analytics task follows an explicit finite-state lifecycle managed by the Head Node and persisted via monotonic task epochs to prevent duplicate execution:

```mermaid
stateDiagram-v2
    [*] --> PENDING: Task Submitted
    PENDING --> SCHEDULED: Head Selects Worker (Epoch N)
    SCHEDULED --> RUNNING: Worker Acknowledges & Starts Stream
    RUNNING --> ADAPTED: Head/Local Adaptive Inference Triggered
    ADAPTED --> RUNNING: Config Applied (Res/FPS/Model)
    RUNNING --> BUFFERED_LOCAL: Head Unreachable (LAN Drop)
    BUFFERED_LOCAL --> RUNNING: Reconnected & Idempotent Sync Complete
    RUNNING --> MIGRATING: Overload Predicted or Preemption
    MIGRATING --> SCHEDULED: Checkpoint Stored -> Reassigned (Epoch N+1)
    RUNNING --> FAILED: Heartbeat Lease Expired
    FAILED --> SCHEDULED: Head Reassigns from Last Checkpoint
    RUNNING --> COMPLETED: Stream Finished
    COMPLETED --> [*]
```

- **Why Checkpointed Task Reassignment instead of Live Container/VM Migration:** Migrating full Docker containers or VM memory across laptop Wi-Fi takes seconds and transfers hundreds of megabytes. Instead, ORBIT-EDGE X checkpoints only **application state** (camera ID, frame index/timestamp, active tracklet metadata, and EMA embeddings) so a warm peer Worker can resume the stream cleanly within sub-second to few-second bounds.

---

## 5. Resource Monitoring and Scheduling Architecture

### 5.1 Telemetry Pipeline

Each node collects metrics at a configurable cadence (e.g., every 1–3 seconds):
- **System (via `psutil`):** Per-core/overall CPU %, RAM used/available, swap pressure, process RSS, NIC bytes sent/received.
- **GPU (optional, via `nvidia-ml-py`):** GPU compute %, VRAM used/total, GPU temperature (gracefully skipped when `ENABLE_NVIDIA_MONITORING=false` or no NVIDIA GPU exists).
- **Application:** Local frame decode queue length, inference latency ($p_{50}, p_{95}$), achieved FPS, dropped frames, SQLite sync backlog count.

### 5.2 Phased Scheduling Engine

1. **MVP Baseline Scheduler (Core):** Deterministic weighted scoring over Worker candidate set $W$:
   $$\text{Score}(w, t) = \alpha \cdot \text{Headroom}_{\text{CPU/RAM}}(w) + \beta \cdot \text{QueueSlack}(w) - \gamma \cdot \text{NetPenalty}(w) - \delta \cdot \text{MigrationCost}(w, t)$$
   Enforces hard feasibility constraints (minimum free RAM, locality of video source if local-only) and cooldown hysteresis to prevent task ping-ponging.
2. **Predictive Resource Intelligence (Recommended):** Uses rolling telemetry windows with `scikit-learn` / `XGBoost` regressors to forecast CPU/queue saturation 5–30 seconds ahead, triggering adaptive inference first and migration only if sustained overload is predicted.
3. **Experimental Optimization (`OR-Tools` / `Stable-Baselines3`):** Evaluated offline and in Stage 5 experiments only after heuristic and predictive baselines are fully measured.

---

## 6. Worker Video-Processing and Collaborative Tracking Pipeline

```mermaid
flowchart LR
    SRC["Local Video / Simulated Camera Feed"] --> DEC["OpenCV Frame Decoder\n(Adaptive Stride & Resize)"]
    DEC --> DET["Object Detector\n(YOLO / YOLOX on ONNX Runtime / PyTorch)"]
    DET --> TRK["Local MOT\n(ByteTrack: Local Track IDs)"]
    TRK --> KFS{"Keyframe / Exit Zone\nor Interval K?"}
    KFS -- Yes --> REID["OSNet Feature Extractor\n(L2-Normalized Embedding)"]
    KFS -- No --> META["Compact Tracklet Record\n(cam_id, local_id, bbox, ts, vel)"]
    REID --> META
    META --> BUF[("SQLite WAL Buffer\n(Idempotent Outbox)")]
    BUF -->|Online| HEAD["Head Node Global ID Engine\n(Topology + Time Window + Cosine Sim)"]
    BUF -.->|Offline| BUF
```

- **Strict Separation of Responsibilities:**
  - **Worker:** Detection + Single-Camera Tracking (`local_track_id`) + Selective `OSNet` Embeddings.
  - **Head Node:** Spatio-temporal filtering (using configured camera adjacency graph and transit-time windows) + bipartite matching (`scipy.optimize.linear_sum_assignment`) to link `local_track_id`s into a `global_track_id`. Matches below similarity thresholds remain `UNCERTAIN` rather than forcing false identity merges.

---

## 7. Fault Detection, Disconnected Operation, and Recovery

### 7.1 Worker Failure & Recovery
1. Worker misses heartbeats beyond `NODE_HEARTBEAT_TIMEOUT_SECONDS` (default 12 s).
2. Head transitions Worker state to `OFFLINE`, invalidates its current epoch lease, and queries the last persisted checkpoint for its assigned streams.
3. Scheduler assigns the stream to a healthy Worker with sufficient headroom under `epoch + 1`.
4. If the old Worker later reconnects, its stale `epoch` is fenced (rejected by Head), preventing duplicate writes.

### 7.2 Network Partition & Disconnected Buffering
- If a Worker loses connectivity to the Head Node while still reading its local stream, it transitions to `BUFFERED_LOCAL`, writes tracklet events with monotonic sequence IDs (`node_id`, `seq_no`, `timestamp`) to SQLite WAL, and retries connection with exponential backoff + jitter.
- Upon reconnection, the Worker drains its SQLite outbox to the Head Node using **idempotent upsert keys (`node_id`, `task_epoch`, `seq_no`)** so network retries never duplicate track records.

### 7.3 Primary Head Node Failover (Optional Extension — Quorum Required)
- Requires **at least 3 nodes** forming an `etcd` Raft cluster so a strict majority ($\ge 2$ of 3) can elect a new Head Node safely.
- In a **2-laptop cluster**, automated leader election is disabled by design to avoid split-brain; one laptop acts as Head and one as Worker (with manual/documented fallback).
- When a primary Head crashes in a 3+ node cluster, its lease expires in `etcd`, a Standby Head Candidate acquires the leader lock with a higher `raft_term`, restores the cluster registry and camera assignments from `etcd`/replicated DB state, and broadcasts the new Head endpoint to Workers.

---

## 8. Dashboard Integration (Cluster Digital Twin)

The React + TypeScript + Vite dashboard connects to the Head Node's FastAPI backend via REST (initial snapshot/history) and WebSockets (live event stream) to display:
- **Topology Graph:** Head, Standby Candidates, Workers, link latency/health status, and camera-to-worker assignments.
- **Node Telemetry:** Live CPU, RAM, optional GPU, queue depth, achieved FPS, and predicted resource-pressure alerts.
- **Analytics & Collaboration View:** Per-camera active track counts, global cross-camera ID transitions, and cumulative bytes saved (metadata bytes vs estimated raw video bitrate).
- **Fault & Recovery Timeline:** Real-time log of heartbeat timeouts, task migrations, SQLite sync backlogs, and leader-election transitions.

---

## 9. Security Considerations

Per [`SECURITY.md`](../SECURITY.md), ORBIT-EDGE X is a research prototype and is not hardened for hostile public internet exposure. Within LAN/Wi-Fi experiments, the architecture enforces:
- **Node Authentication:** Workers present pre-shared bootstrap credentials or signed X.509 client certs (`cryptography`) during registration and receive scoped `PyJWT` session tokens.
- **Transport Encryption:** TLS/mTLS on gRPC and HTTPS/WSS channels outside isolated localhost debug runs.
- **Signed & Fenced Control Commands:** Task assignments and migration triggers carry `(head_term, task_epoch)` and signatures to reject stale leaders or spoofed control messages.
- **Data Minimization:** Retaining only compact bounding boxes and embeddings on the wire minimizes exposure of raw video footage across shared networks.
