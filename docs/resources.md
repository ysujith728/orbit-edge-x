# Technical Resource Catalogue

> **Status:** Planning & Architecture Foundation  
> **Note on Verification:** All external URLs, licenses, and capabilities listed below were verified against official documentation and repositories. Where a feature or integration is proposed for a later phase, it is explicitly marked as **Planned**, **Optional**, or **Experimental**. Exact package versions should be pinned in `pyproject.toml` / `package.json` once implementation begins and verified against the team's laptop OS, Python version, and CPU/GPU hardware.

This catalogue documents the verified software tools, libraries, protocols, and infrastructure evaluated for **ORBIT-EDGE X**. Every resource is categorized by implementation priority:

- **Core:** Essential for the minimum viable multi-laptop cluster and primary demonstration.
- **Recommended:** Strongly advised for production-quality research evaluation, observability, or reliability.
- **Optional:** Useful depending on deployment environment, team preference, or specific experiment setups.
- **Experimental:** Advanced research extensions to implement only after the Core pipeline is stable and benchmarked.

---

## 1. Programming Languages and Frameworks

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **Python 3.11+** | Primary backend, orchestration, and AI/CV runtime | Implements Head Node services, Worker Node agents, telemetry collectors, schedulers, and CV pipelines | [docs.python.org](https://docs.python.org/) | **Core** |
| **asyncio (Python stdlib)** | Asynchronous I/O and concurrent task execution | Drives non-blocking heartbeat listeners, gRPC/WebSocket streams, and worker event loops | [docs.python.org/3/library/asyncio.html](https://docs.python.org/3/library/asyncio.html) | **Core** |
| **TypeScript** | Statically typed frontend language | Ensures type safety across dashboard telemetry schemas, cluster topology views, and API clients | [typescriptlang.org/docs](https://www.typescriptlang.org/docs/) | **Core** |

### Resource Profiles

- **Python 3.11+ (`PSF License`)**
  - **What it is:** General-purpose programming language with native support for scientific computing, AI/ML, and networked services.
  - **Why ORBIT-EDGE X needs it:** Unifies control-plane orchestration (FastAPI/gRPC), system monitoring (`psutil`), ML/scheduling (`scikit-learn`), and computer vision (`PyTorch`, `OpenCV`, `ByteTrack`) in one runtime across heterogeneous Windows/Linux/macOS laptops. CI is already configured for Python 3.11 in [python-ci.yml](../.github/workflows/python-ci.yml).
  - **Modules:** All Head Node, Worker Node, scheduler, and evaluation scripts.
  - **Setup:** Install Python 3.11+ from [python.org](https://www.python.org/downloads/) and isolate dependencies with `python -m venv .venv`.

- **TypeScript (`Apache-2.0`)**
  - **What it is:** Statically typed superset of JavaScript compiling to standard JS.
  - **Why ORBIT-EDGE X needs it:** Prevents schema drift between backend Pydantic telemetry models and the React cluster dashboard.
  - **Modules:** Cluster Digital Twin & Monitoring Dashboard.
  - **Setup:** Installed via `npm install -D typescript` inside the future frontend package.

---

## 2. Edge Computing and Distributed Systems

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **Heartbeat & Lease Protocol (Custom over gRPC/HTTP)** | Node liveness and failure detection | Detects crashed or partitioned Worker Nodes and triggers task reassignment within bounded timeouts | Internal design ([architecture.md](./architecture.md)) | **Core** |
| **Local Checkpoint & Event Buffer (SQLite WAL)** | Connectivity-aware persistence | Buffers tracking metadata and task checkpoints locally during LAN/Wi-Fi drops for post-reconnect sync | [sqlite.org/docs.html](https://www.sqlite.org/docs.html) | **Core** |
| **etcd** | Distributed key-value store with Raft consensus | Replicates Head Node control-plane state and performs quorum-based leader election for Head failover | [etcd.io/docs](https://etcd.io/docs/) | **Optional** |
| **Raft Consensus Specification** | Fault-tolerant leader election design reference | Guides split-brain prevention, quorum sizing (minimum 3 voting nodes), and term-based state replication | [raft.github.io](https://raft.github.io/) | **Optional** |

### Resource Profiles

- **etcd (`Apache-2.0`)**
  - **What it is:** Strongly consistent, distributed key-value store powered by the Raft consensus algorithm.
  - **Functionality:** Leader election, distributed locks/leases, watchable state changes, and replicated control-plane storage.
  - **Why ORBIT-EDGE X needs it:** Essential only when implementing **Head Node failover** (Module 4.10) without split-brain risk. For the initial prototype (1 Head + 2+ Workers), simple heartbeat leases are sufficient; etcd is introduced when moving to multi-node quorum resilience (3+ nodes running etcd members).
  - **Modules:** Fault-Tolerant Cluster Management, Standby Head Candidates.
  - **Setup:** Run single- or multi-node clusters via official binaries or Docker containers documented at [etcd.io/docs](https://etcd.io/docs/).

- **Architecture Note on Consensus & Task Migration:**
  - *Verified engineering constraint:* Consensus protocols like Raft require a strict majority quorum ($\lfloor N/2 \rfloor + 1$). In a 3-laptop cluster (1 Head + 2 Workers), losing 1 laptop still leaves 2 nodes (quorum = 2), enabling safe failover. In a 2-laptop setup, automated leader election cannot distinguish a Head crash from a network partition without an external witness.
  - *Task migration:* Rather than heavy VM/container live memory migration (e.g., CRIU), ORBIT-EDGE X uses **application-level checkpointed task reassignment** (saving camera stream offsets, active track state, and tracklet buffers) because it is portable across heterogeneous laptops running Windows, macOS, or Linux.

---

## 3. Backend and Communication

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **FastAPI** | High-performance async REST & WebSocket API framework | Exposes Head Node control APIs, cluster status endpoints, and dashboard WebSocket feeds | [fastapi.tiangolo.com](https://fastapi.tiangolo.com/) | **Core** |
| **Pydantic** | Data validation and schema serialization | Validates node registration payloads, telemetry records, task specs, and tracking metadata | [docs.pydantic.dev](https://docs.pydantic.dev/) | **Core** |
| **gRPC (Python)** | Strongly typed, binary RPC over HTTP/2 | Handles low-latency Head–Worker task dispatch, heartbeats, streaming telemetry, and peer metadata exchange | [grpc.io/docs/languages/python](https://grpc.io/docs/languages/python/) | **Core** |
| **WebSockets (`websockets` / FastAPI)** | Full-duplex real-time browser streaming | Pushes live node utilization, topology updates, tracking events, and fault alerts to the React UI | [websockets.readthedocs.io](https://websockets.readthedocs.io/) | **Core** |
| **Eclipse Paho MQTT** | Lightweight publish/subscribe messaging client | Optional pub/sub event bus for decoupled telemetry broadcast and cross-worker tracking notifications | [eclipse.dev/paho](https://eclipse.dev/paho/files/paho.mqtt.python/html/index.html) | **Recommended** |
| **Eclipse Mosquitto** | Open-source MQTT v5/v3.1.1 broker | Optional lightweight broker when MQTT pub/sub is enabled for telemetry and metadata fan-out | [mosquitto.org](https://mosquitto.org/) | **Recommended** |

### Resource Profiles

- **FastAPI (`MIT`) & Pydantic (`MIT`)**
  - **What they are:** Modern Python async web framework and Rust-accelerated data validation library.
  - **Why ORBIT-EDGE X needs them:** Provides auto-documented OpenAPI endpoints for cluster management, WebSocket support for the live dashboard, and strict runtime validation of distributed payloads.
  - **Modules:** Head Node API Gateway, Worker Control Endpoint, Dashboard Backend.
  - **Setup:** `pip install fastapi uvicorn pydantic`

- **gRPC Python (`Apache-2.0`)**
  - **What it is:** High-performance RPC framework using Protocol Buffers (`.proto`) and HTTP/2 multiplexing.
  - **Why ORBIT-EDGE X needs it:** Minimizes serialization overhead and network bytes when Workers exchange compact feature embeddings, bounding boxes, and telemetry with the Head Node or peer Workers. Supports bidirectional streaming and explicit deadlines/timeouts.
  - **Modules:** Inter-Node Control & Metadata Plane.
  - **Setup:** `pip install grpcio grpcio-tools`

- **Eclipse Paho MQTT & Eclipse Mosquitto (`EPL-2.0` / `EDL-1.0`)**
  - **What they are:** Lightweight pub/sub protocol client (`paho-mqtt`) and broker (`mosquitto`), already referenced in [`.env.example`](../.env.example).
  - **Why ORBIT-EDGE X uses them (Recommended, not strictly mandatory for MVP):** Useful for decoupled one-to-many telemetry and cross-camera alert topics with configurable QoS levels (QoS 0/1). However, if the team prefers keeping infrastructure minimal for MVP, gRPC + FastAPI WebSockets alone can cover all communication without operating a separate MQTT broker.
  - **Modules:** Telemetry & Metadata Event Bus (optional pub/sub layer).
  - **Setup:** `pip install paho-mqtt`; broker via `mosquitto` container or native package from [mosquitto.org](https://mosquitto.org/).

---

## 4. Computer Vision and AI

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **PyTorch** | Deep learning runtime and tensor engine | Executes object detection, Re-ID feature extraction, and neural inference on CPU or CUDA GPU | [pytorch.org](https://pytorch.org/) / [github.com/pytorch/pytorch](https://github.com/pytorch/pytorch) | **Core** |
| **OpenCV (`opencv-python`)** | Video decoding, frame resizing, and image ops | Reads local video streams, handles resolution scaling for adaptive inference, and crops detections | [opencv.org](https://opencv.org/) / [github.com/opencv/opencv](https://github.com/opencv/opencv) | **Core** |
| **ONNX Runtime** | Cross-platform optimized inference engine | Accelerates exported detector and Re-ID models on heterogeneous laptop CPUs (x86/ARM) and GPUs | [onnxruntime.ai](https://onnxruntime.ai/) / [github.com/microsoft/onnxruntime](https://github.com/microsoft/onnxruntime) | **Core** |
| **Ultralytics YOLO** | Pretrained real-time object detectors | Primary candidate for fast per-frame person/vehicle detection on laptop Workers (**Note AGPL-3.0 license**) | [docs.ultralytics.com](https://docs.ultralytics.com/) / [github.com/ultralytics/ultralytics](https://github.com/ultralytics/ultralytics) | **Core** |
| **YOLOX** | Permissively licensed anchor-free YOLO detector | Alternative object detector with **Apache-2.0** license if avoiding AGPL-3.0 constraints | [github.com/Megvii-BaseDetection/YOLOX](https://github.com/Megvii-BaseDetection/YOLOX) | **Optional** |
| **ByteTrack** | High-speed motion-based multi-object tracker | Associates local frame detections into per-camera tracklets without requiring heavy Re-ID on every frame | [github.com/FoundationVision/ByteTrack](https://github.com/FoundationVision/ByteTrack) | **Core** |
| **Torchreid / OSNet** | Lightweight person Re-Identification (Re-ID) | Extracts compact appearance embeddings for cross-camera identity association on selected tracklet keyframes | [github.com/KaiyangZhou/deep-person-reid](https://github.com/KaiyangZhou/deep-person-reid) | **Core** |
| **TrackEval** | Standardized MOT benchmark evaluator | Computes HOTA, IDF1, MOTA, and ID-switch metrics offline against ground-truth labels | [github.com/JonathonLuiten/TrackEval](https://github.com/JonathonLuiten/TrackEval) | **Recommended** |
| **BoxMOT** | Modular plug-and-play MOT tracker suite | Optional wrapper combining BoT-SORT/StrongSORT/ByteTrack + Re-ID (**Note AGPL-3.0 license**) | [github.com/mikel-brostrom/boxmot](https://github.com/mikel-brostrom/boxmot) | **Optional** |

### Worker Video-Processing Pipeline Mapping

To prevent confusion between single-camera and cross-camera tasks, the Worker Edge Node pipeline strictly separates four stages:

1. **Object Detection (`Ultralytics YOLO` or `YOLOX` via `ONNX Runtime` / `PyTorch`):** Processes decoded frames from `OpenCV` to emit bounding boxes, class IDs, and confidence scores (`[x1, y1, x2, y2, conf, cls]`). Adaptive inference adjusts input resolution (e.g., `640` vs `416`), frame skip stride, or model variant (`n`/`s`/`m`) based on Head Node scheduling policies.
2. **Single-Camera Multi-Object Tracking (`ByteTrack`):** Runs locally on each Worker using Kalman-filter motion prediction and two-stage IoU matching (high- and low-confidence boxes) to assign persistent **local track IDs** within one camera stream.
3. **Appearance Feature Extraction (`OSNet` via `Torchreid` / `ONNX Runtime`):** Triggered selectively (e.g., on track initialization, every $K$ frames, or at camera exit zones) on cropped bounding boxes to generate compact L2-normalized embedding vectors (e.g., 512-D float32/float16) for cross-camera matching—avoiding raw image transmission.
4. **Global Identity Association (Head Node / Peer Metadata Coordinator):** Aggregates compact tracklet summaries (`camera_id`, `local_track_id`, `timestamp`, `exit/entry zone`, `velocity vector`, `appearance embedding`) and solves cross-camera matching using cosine appearance similarity + spatio-temporal camera-topology feasibility (via Hungarian assignment / `scipy.optimize.linear_sum_assignment`). Ambiguous matches remain unresolved/uncertain rather than forcing false merges.

> [!IMPORTANT]
> **Licensing Notice for Computer Vision Tools:**  
> - **Ultralytics YOLO** and **BoxMOT** are licensed under **AGPL-3.0** (commercial closed-source distribution requires an enterprise license, though academic/open-source AGPL-compatible use is permitted).  
> - **YOLOX** (`Apache-2.0`), **ByteTrack** (`MIT`), **Torchreid/OSNet** (`MIT`), **ONNX Runtime** (`MIT`), **OpenCV** (`Apache-2.0`), and **PyTorch** (`BSD-3-Clause`) use permissive licenses. If the team plans permissive licensing (e.g., MIT/Apache-2.0) for ORBIT-EDGE X, prefer exporting permissive weights or using YOLOX / torchvision / RT-DETR (Apache-2.0) or keeping AGPL components strictly documented.

- **Setup References:**
  - PyTorch (CPU or CUDA): [pytorch.org/get-started/locally](https://pytorch.org/get-started/locally/)
  - ONNX Runtime: `pip install onnxruntime` (CPU) or `pip install onnxruntime-gpu`
  - OpenCV: `pip install opencv-python-headless` (recommended on headless/server workers)
  - Ultralytics: `pip install ultralytics`
  - Torchreid: install from [KaiyangZhou/deep-person-reid](https://github.com/KaiyangZhou/deep-person-reid)

---

## 5. Scheduling and Optimization

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **psutil** | Cross-platform CPU, RAM, disk, and network I/O telemetry | Collects live per-laptop system utilization on every Worker and Head Node | [psutil.readthedocs.io](https://psutil.readthedocs.io/) | **Core** |
| **nvidia-ml-py** | Official Python bindings for NVIDIA NVML | Queries GPU utilization, VRAM usage, and temperature on laptops equipped with NVIDIA GPUs | [pypi.org/project/nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/) | **Recommended** |
| **SciPy (`scipy.optimize`)** | Linear assignment and numerical optimization | Solves bipartite task-to-worker matching and cross-camera global ID assignment (`linear_sum_assignment`) | [docs.scipy.org/doc/scipy](https://docs.scipy.org/doc/scipy/) | **Core** |
| **Scikit-learn** | Lightweight classical ML models | Trains baseline regressors (e.g., Ridge, Random Forest, Gradient Boosting) for short-horizon CPU/RAM pressure prediction | [scikit-learn.org](https://scikit-learn.org/) | **Recommended** |
| **XGBoost** | Gradient-boosted decision trees | High-accuracy tabular predictor for task execution latency and node load forecasting | [xgboost.readthedocs.io](https://xgboost.readthedocs.io/) | **Optional** |
| **Google OR-Tools** | Combinatorial constraint & MILP/CP-SAT solver | Formulates constrained multi-objective task placement (deadlines, bandwidth, migration cost) for optimal offline/periodic scheduling | [developers.google.com/optimization](https://developers.google.com/optimization) | **Optional** |
| **Optuna** | Hyperparameter & threshold tuning | Tunes scheduler weights, prediction horizons, and adaptive-inference thresholds offline | [optuna.readthedocs.io](https://optuna.readthedocs.io/) | **Optional** |
| **Gymnasium & Stable-Baselines3** | RL environment API and algorithms (PPO/DQN) | **Experimental only:** Evaluates RL-based adaptive scheduling after heuristic and supervised predictive baselines are established | [gymnasium.farama.org](https://gymnasium.farama.org/) / [stable-baselines3.readthedocs.io](https://stable-baselines3.readthedocs.io/) | **Experimental** |

### Scheduling Implementation Guidance (Phased Approach)

Do **not** start with Reinforcement Learning or complex MILP solvers:
1. **Phase 1 (Core Baseline):** Implement deterministic **heuristic & weighted-score scheduling** using live `psutil` + `nvidia-ml-py` telemetry, queue length, and network RTT, solved via greedy ranking or `scipy.optimize.linear_sum_assignment`.
2. **Phase 2 (Predictive Scheduling — Recommended):** Add short-horizon resource forecasting (5–30 s lookahead) using `scikit-learn` (or `XGBoost`) trained on collected cluster telemetry traces, triggering proactive offloading or adaptive inference before CPU/RAM saturation occurs.
3. **Phase 3 (Optimization & RL — Experimental):** Benchmark `OR-Tools` CP-SAT for global batch reassignment and `Gymnasium` + `Stable-Baselines3` strictly as comparative research experiments against Phase 1 and Phase 2 baselines.

- **Setup:** `pip install psutil scipy scikit-learn` (Core/Recommended); `pip install nvidia-ml-py` (for NVIDIA GPUs; note that `nvidia-ml-py` is the official NVIDIA package replacing older unmaintained `pynvml` forks).

---

## 6. Databases and Caching

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **SQLite** | Embedded ACID relational database | Local Worker persistence for offline tracking event buffers, task checkpoints, and sync queues | [sqlite.org/docs.html](https://www.sqlite.org/docs.html) | **Core** |
| **SQLAlchemy** | Python SQL toolkit and async ORM | Provides unified database models across Worker SQLite and Head Node PostgreSQL | [sqlalchemy.org](https://www.sqlalchemy.org/) | **Recommended** |
| **PostgreSQL** | Client-server relational database | Head Node persistent storage for cluster history, global track registries, experiment logs, and audit trails | [postgresql.org/docs](https://www.postgresql.org/docs/) | **Recommended** |
| **Redis** | In-memory data store and stream cache | Optional fast ephemeral state cache / pub-sub if Head Node throughput demands sub-ms key lookups (**Note RSALv2/AGPLv3 license**) | [redis.io/docs](https://redis.io/docs/) | **Optional** |

### Resource Profiles

- **SQLite (`Public Domain`)**
  - **Why ORBIT-EDGE X needs it:** Zero-configuration embedded storage already specified in [`.env.example`](../.env.example). Enabling Write-Ahead Logging (`PRAGMA journal_mode=WAL;`) lets a Worker concurrently write local tracking events and read pending sync batches when LAN connectivity recovers.
- **PostgreSQL (`PostgreSQL License`)**
  - **Why ORBIT-EDGE X needs it:** Centralizes historical telemetry, global cross-camera track identities, and multi-run experiment metrics on the Head Node. For a small MVP, SQLite on the Head Node also works; PostgreSQL is recommended once concurrent dashboard queries and experiment logging scale up.
- **Redis (`Dual AGPLv3 / RSALv2`):** Only adopt if profiling reveals Head Node in-memory Python dictionaries or SQLite/PostgreSQL queries are a bottleneck. Avoid unnecessary broker complexity in MVP.

---

## 7. Frontend and Dashboard

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **React** | Component-based web UI library | Builds the live Cluster Digital Twin, node health cards, camera views, and fault/recovery timelines | [react.dev](https://react.dev/) | **Core** |
| **Vite** | Fast frontend dev server and bundler | Compiles and serves the TypeScript + React dashboard during local LAN testing | [vite.dev](https://vite.dev/) | **Core** |
| **Recharts** | Composable React charting library | Renders live CPU/RAM/GPU utilization, FPS, latency, and bandwidth time-series charts | [recharts.org](https://recharts.org/) | **Recommended** |
| **Plotly (`plotly.py` / `plotly.js`)** | Interactive analytical plotting | Generates offline/publication-quality experiment comparison plots (box plots, CDFs, Pareto frontiers) | [plotly.com/python](https://plotly.com/python/) | **Recommended** |

- **Setup:** `npm create vite@latest dashboard -- --template react-ts` and `npm install recharts` (MIT licenses for React, Vite, Recharts, and Plotly).

---

## 8. Monitoring and Observability

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **Prometheus** | Time-series metrics scraper & alert rules | Scrapes `/metrics` endpoints on Head and Worker nodes for CPU, queue depth, FPS, inference latency, and sync backlog | [prometheus.io/docs](https://prometheus.io/docs/) | **Recommended** |
| **Grafana** | Operational metrics dashboards | Optional pre-built engineering dashboards for multi-node hardware/network debugging (**Note AGPLv3 license**) | [grafana.com/docs](https://grafana.com/docs/) | **Optional** |

- **Design Note:** For the project's primary user-facing **Edge Digital Twin & Dashboard**, the custom **React + FastAPI WebSocket** UI is **Core** because it displays cluster-specific entities (camera topology, global track IDs, task migrations, leader election events). **Prometheus** (`Apache-2.0`) is **Recommended** for standardized time-series metric collection during reproducible experiments, while **Grafana** (`AGPLv3`) is **Optional** as an internal engineering/debugging dashboard.

---

## 9. Deployment and Containerization

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **Docker & Docker Compose** | Containerization and multi-service orchestration | Packages Head services (FastAPI, PostgreSQL, Prometheus, Mosquitto) and optional containerized Workers for reproducible runs | [docs.docker.com/compose](https://docs.docker.com/compose/) | **Recommended** |
| **K3s** | Lightweight CNCF-certified Kubernetes | **Optional/Experimental:** Evaluates automated container scheduling vs ORBIT-EDGE X's custom predictive video orchestrator | [k3s.io](https://k3s.io/) | **Optional** |

- **Laptop Heterogeneity Note:** On multi-laptop LAN setups (especially mixed Windows/macOS/Linux laptops where Docker Desktop adds GPU passthrough or network-bridge friction), **Python virtual environments (`venv`)** remain supported as a Core local execution mode alongside **Docker Compose** (`Apache-2.0` CLI; check Docker Desktop subscription terms for commercial/enterprise environments).

---

## 10. Testing and Benchmarking

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **pytest** | Python unit and integration test runner | Tests scheduler logic, idempotent sync handlers, heartbeat timeouts, and mock Worker/Head failover | [docs.pytest.org](https://docs.pytest.org/) | **Core** |
| **Ruff** | Fast Python linter and code formatter | Enforces code quality and formatting in local development and CI ([python-ci.yml](../.github/workflows/python-ci.yml)) | [docs.astral.sh/ruff](https://docs.astral.sh/ruff/) | **Core** |
| **Linux `tc / netem`** | Kernel-level network traffic control | Injects controlled latency, jitter, packet loss, and bandwidth caps on Linux laptops during network-impairment experiments | [man7.org/linux/man-pages/man8/tc-netem.8.html](https://man7.org/linux/man-pages/man8/tc-netem.8.html) | **Recommended** |
| **Toxiproxy** | Cross-platform TCP proxy fault simulator | Simulates latency, bandwidth throttling, and abrupt connection drops on Windows/macOS/Linux without requiring kernel `tc` privileges | [github.com/Shopify/toxiproxy](https://github.com/Shopify/toxiproxy) | **Recommended** |
| **iperf3** | Network throughput & jitter measurement | Benchmarks baseline LAN/Wi-Fi capacity between laptops before running distributed experiments | [software.es.net/iperf](https://software.es.net/iperf/) | **Recommended** |
| **Wireshark** | Network packet capture and protocol analyzer | Verifies actual payload bytes transferred (raw video vs compact metadata) and inspects gRPC/MQTT traffic | [wireshark.org](https://www.wireshark.org/) | **Optional** |
| **Locust** | Distributed Python load generator | Stress-tests Head Node APIs, telemetry ingestion, and bursty task submission rates | [docs.locust.io](https://docs.locust.io/) | **Optional** |

- **Cross-Platform Network Testing Tip:** Because team laptops may run Windows as well as Linux, **Toxiproxy** (`MIT`) is strongly recommended alongside **Linux `tc/netem`** (`GPL-2.0-or-later`) so any team member can deterministically inject TCP latency, rate limits, and partitions between Worker and Head endpoints.

---

## 11. Security

| Resource | Purpose | ORBIT-EDGE X usage | Official source | Priority |
|---|---|---|---|---|
| **TLS / mTLS (`ssl` / OpenSSL / gRPC TLS)** | Transport encryption and node identity verification | Encrypts LAN/Wi-Fi traffic and authenticates Head–Worker gRPC and HTTPS/WSS channels | [grpc.io/docs/guides/auth](https://grpc.io/docs/guides/auth/) | **Recommended** |
| **PyJWT** | JSON Web Token (RFC 7519) signing & verification | Issues short-lived node capability tokens and signed task-assignment commands | [pyjwt.readthedocs.io](https://pyjwt.readthedocs.io/) | **Recommended** |
| **cryptography (Python)** | Low-level cryptographic primitives and X.509 | Generates local cluster CA/certs and verifies HMAC/Ed25519 signatures on control-plane messages | [cryptography.io](https://cryptography.io/) | **Recommended** |

- **Scope Reminder (per [SECURITY.md](../SECURITY.md)):** ORBIT-EDGE X is a research and educational prototype. For baseline controlled LAN experiments, pre-shared cluster tokens / JWTs (`PyJWT`, `MIT`) and self-signed TLS certificates (`cryptography`, `Apache-2.0`/`BSD-3-Clause`) prevent unauthorized nodes from joining the cluster or injecting forged commands.
