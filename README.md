# ORBIT-EDGE X

### An Intelligent Self-Organizing Hierarchical Edge Computing Framework for Predictive Resource Orchestration, Collaborative Multi-Camera Intelligence, and Fault-Tolerant Execution

> **Project type:** Edge Computing  
> **Deployment:** Software-based, multi-laptop edge cluster  
> **Primary application:** Collaborative multi-camera video analytics  
> **Core idea:** Multiple laptops cooperate as a self-managing edge computing cluster. A Head Node monitors and coordinates Worker Nodes, while each Worker performs computation locally and collaborates with the others.

---

## 1. Project Overview

ORBIT-EDGE X is a software-based hierarchical edge computing platform designed to manage and optimize computational workloads across multiple heterogeneous devices.

The system consists of a **Head Edge Node** and multiple independent **Worker Edge Nodes**, implemented using laptops connected through a local wireless network. The Head Node monitors worker resources, network conditions, workload queues, and execution health. It uses this information to schedule tasks, predict resource pressure, and coordinate workload migration.

Each Worker Node performs AI-based video processing locally. Workers detect and track objects in their assigned video streams, then exchange compact tracking metadata to support cross-camera identity association and trajectory analysis. The system avoids continuously sending raw video to a central server.

ORBIT-EDGE X is designed to adapt when resource availability or network conditions change. Workers can continue local processing during temporary disconnections and synchronize buffered records after connectivity returns. The cluster also includes a fault-tolerant control plane: if the primary Head Node fails, eligible nodes can elect a replacement and restore cluster management from replicated state.

A web-based dashboard provides a live view of the cluster, including device health, resource utilization, camera assignments, task execution, network conditions, tracking results, and recovery events.

## 2. Project Goals

- Build a hierarchical edge cluster using multiple laptops as independent computing nodes.
- Perform AI inference and video processing locally on Worker Nodes.
- Monitor CPU, RAM, GPU (where available), temperature, network conditions, and workload queues.
- Predict resource pressure and make resource-aware scheduling decisions.
- Support task offloading and selected forms of collaborative model execution.
- Enable collaborative multi-camera tracking through compact metadata exchange.
- Maintain local operation during network interruptions and synchronize buffered records after reconnection.
- Recover from Worker Node failures and support Head Node failover.
- Evaluate whether the proposed orchestration improves latency, resource balance, communication cost, tracking quality, and resilience compared with simpler approaches.

## 3. System Architecture

The system uses a hierarchical architecture. The Head Node manages the cluster control plane, while Worker Nodes perform the application computation close to their assigned data sources.

```mermaid
flowchart TB
    UI[Web Dashboard / User Interface]
    HEAD[Primary Head Node\nCluster Controller and Scheduler]
    B[Worker Node B\nCamera 1 Processing]
    C[Worker Node C\nCamera 2 Processing]
    D[Worker Node D\nCamera 3 Processing]
    TWIN[Cluster State / Digital Twin]
    DATA[Global Tracking and Metadata Registry]
    BACKUP[Standby Head Candidates\nReplicated Control State]

    UI --> HEAD
    HEAD <--> B
    HEAD <--> C
    HEAD <--> D
    B <--> C
    C <--> D
    B --> DATA
    C --> DATA
    D --> DATA
    HEAD <--> TWIN
    HEAD <--> BACKUP
```

### 3.1 Head Node

The Head Node is responsible for cluster-level coordination. It does not perform all video inference itself.

Its responsibilities include:

- Discovering and registering Worker Nodes.
- Collecting heartbeats and resource telemetry.
- Maintaining the cluster registry and global system state.
- Assigning cameras and computational tasks to workers.
- Predicting resource pressure and selecting scheduling actions.
- Coordinating task migration and recovery.
- Maintaining global tracking metadata.
- Managing standby-head election and cluster reconfiguration.
- Exposing cluster status and analytics through the dashboard.

### 3.2 Worker Nodes

Each Worker Node is an independent edge device that performs computation locally.

Its responsibilities include:

- Reading and processing its assigned video stream.
- Running object detection and local multi-object tracking.
- Extracting appearance features when required for cross-camera re-identification.
- Generating compact trajectory and event metadata.
- Reporting resource measurements and health status.
- Maintaining local task queues and persistent event buffers.
- Continuing local processing during temporary disconnections.
- Participating in task migration or collaborative inference when selected.

### 3.3 Example Laptop Deployment

| Device | Role | Main responsibility |
|---|---|---|
| Laptop A | Primary Head Node | Cluster orchestration, scheduling, monitoring, and global tracking state |
| Laptop B | Worker Node 1 | Local processing of Camera 1 video |
| Laptop C | Worker Node 2 | Local processing of Camera 2 video |
| Laptop D | Worker Node 3 | Local processing of Camera 3 video |
| Optional phone / Laptop E | Client or additional node | Submit tasks, view status, or participate as another edge node |

Pre-recorded videos from a multi-camera dataset can be replayed as camera feeds. This allows the project to be demonstrated without purchasing physical CCTV cameras, Raspberry Pi boards, or sensors. The laptops perform the actual edge computation; the video inputs are simulated.

## 4. Core Modules

### 4.1 Hierarchical Edge Cluster Management

Provides Head/Worker registration, node discovery, heartbeat monitoring, cluster membership, and device capability profiles.

### 4.2 Predictive Resource Intelligence

Collects historical and live resource measurements to estimate future CPU, memory, GPU, and queue pressure. Initial implementations can use rule-based thresholds and supervised prediction; more advanced versions can evaluate reinforcement-learning policies.

### 4.3 Intelligent Task Scheduling

Selects where tasks should execute using resource availability, expected execution time, queue length, network latency, bandwidth, task priority, deadline, and migration cost.

### 4.4 Adaptive Multi-Camera Analytics

Runs local object detection and tracking on each Worker Node. Candidate components include YOLO for detection, ByteTrack for local tracking, OSNet or a comparable model for appearance representation, and Kalman-filter-based trajectory prediction.

### 4.5 Collaborative Tracking and Global Identity Management

Exchanges compact tracking metadata between workers and associates local track IDs across camera views using appearance similarity, timestamps, camera topology, movement direction, and predicted arrival time. Uncertain associations should be retained as uncertain rather than forced into a global identity.

### 4.6 Adaptive Inference

Adjusts inference settings according to node resources and application needs. Possible controls include input resolution, frame-processing rate, model size, and metadata update frequency. Tracking quality must be measured alongside resource savings.

### 4.7 Dynamic Workload Migration

Moves suitable tasks between workers when a node is overloaded or unavailable. Migration should account for task state, input availability, transfer cost, dependencies, duplicate execution, and recovery checkpoints.

### 4.8 Collaborative Model Execution

An advanced extension that partitions selected neural-network inference workloads across multiple workers. The Head Node chooses partition locations based on model execution cost, intermediate activation size, available resources, and network performance. This should be enabled only when partitioning is likely to outperform local execution or whole-task offloading.

### 4.9 Connectivity-Aware Synchronization

Workers persist tracking events locally during network interruptions. After reconnection, they synchronize buffered records, handle duplicates and out-of-order messages, and reconcile pending identity updates.

### 4.10 Fault-Tolerant Cluster Management

Uses heartbeat-based failure detection, replicated control state, and a consensus-based leader-election mechanism so that an eligible Worker can become the new Head Node after primary-head failure. A quorum is required for safe leader election; the design must handle network partitions and avoid split-brain operation.

### 4.11 Edge Digital Twin and Monitoring Dashboard

Visualizes node topology, health, CPU/RAM/GPU usage, network links, camera assignments, active tasks, predictions, migrations, tracking identities, synchronization state, and recovery events.

### 4.12 Security and Trust Management

Provides authenticated node registration, encrypted inter-node communication, role-based permissions, signed task commands, audit logs, and basic detection of abnormal node behavior.

## 5. Role of Edge Computing

Edge computing is central to ORBIT-EDGE X. Each Worker Node processes its assigned video stream close to the source instead of continuously transmitting raw video to a centralized cloud server. Detection, local tracking, and initial decision-making take place on the laptop that acts as the edge device.

Only information required for collaboration—such as trajectory records, timestamps, local track identifiers, confidence values, and selected appearance features—is exchanged between nodes. This can reduce network traffic compared with continuous raw-video transfer.

The Head Node coordinates the cluster, but it does not replace local processing on the workers. Distributed execution allows the system to use nearby computing resources, while local buffering allows workers to continue operating during temporary network failures. Predictive scheduling and adaptive inference aim to balance processing quality against limited edge resources and changing network conditions.

These benefits are hypotheses to be measured, not assumed. A powerful centralized server may execute a model faster than a laptop, and metadata or feature exchange still consumes bandwidth. Evaluation must compare end-to-end performance under different hardware and network conditions.

## 6. Research Objectives

1. Develop a hierarchical edge computing cluster using multiple heterogeneous laptop-based devices.
2. Implement resource monitoring and predictive workload management across distributed nodes.
3. Develop adaptive scheduling and task-offloading strategies that consider both computation and communication costs.
4. Enable collaborative multi-camera tracking through local inference and compact metadata exchange.
5. Adapt inference configurations to changing resource availability while measuring tracking-quality impact.
6. Maintain local processing and recover collaborative tracking information after network interruptions.
7. Implement fault-tolerant cluster management with replicated control state and leader election.
8. Investigate when collaborative model partitioning is beneficial compared with local execution and whole-task offloading.
9. Evaluate the framework against centralized processing, independent edge execution, and static hierarchical scheduling.

## 7. Evaluation Plan

The proposed system should be compared against progressively stronger baselines:

| Configuration | Description |
|---|---|
| Baseline 1 | Centralized processing on one laptop |
| Baseline 2 | Independent local processing on each Worker Node |
| Baseline 3 | Head/Worker cluster with static or round-robin scheduling |
| Baseline 4 | Resource-aware scheduling without prediction or adaptive inference |
| Proposed | ORBIT-EDGE X with predictive scheduling, adaptive inference, synchronization, and fault recovery |

Suggested measurements:

| Category | Metrics |
|---|---|
| Tracking quality | HOTA, IDF1, identity switches, detection quality |
| Inference | Frames per second, inference latency, processing time |
| Scheduling | Task completion time, queue delay, deadline misses, makespan |
| Resource usage | CPU, RAM, GPU utilization, load imbalance |
| Network | Bandwidth, latency, packet loss, metadata bytes transferred |
| Migration | Migration time, task interruption, duplicate or lost work |
| Resilience | Worker recovery time, Head failover time, successful task recovery |
| Synchronization | Backlog size, reconciliation time, duplicate handling |

Network experiments can include normal connectivity, increased latency, bandwidth limits, packet loss, temporary disconnection, worker failure, and primary-head failure.

## 8. Proposed Technology Stack

| Layer | Proposed technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend / APIs | Python, FastAPI, Pydantic |
| Inter-node communication | gRPC/Protocol Buffers, MQTT where appropriate |
| Computer vision | PyTorch, OpenCV, Ultralytics YOLO |
| Local tracking | ByteTrack |
| Re-identification | OSNet / Torchreid or a comparable model |
| Inference optimization | ONNX Runtime |
| Resource monitoring | psutil, NVIDIA NVML where supported |
| Scheduling / prediction | Scikit-learn, XGBoost, Optuna; Gymnasium and Stable-Baselines3 for advanced experiments |
| Cluster state | etcd or another Raft-based implementation for leader election and replicated state |
| Database | PostgreSQL for global state, SQLite for local worker persistence |
| Metrics and dashboards | Prometheus, Grafana, Plotly |
| Deployment | Docker, Docker Compose; K3s as an optional advanced extension |
| Network testing | Linux `tc/netem`, iperf3, Wireshark |

The exact versions should be pinned after checking compatibility with the operating system, Python version, and available CPU/GPU hardware. GPU acceleration is optional; workers should be able to run CPU inference when no compatible GPU is available.

## 9. Proposed Datasets and Test Inputs

- **CityFlow / CityFlowV2:** Multi-camera vehicle tracking and cross-camera association.
- **MOT17 / MOT20:** Object detection and within-camera multi-object tracking evaluation.
- **AI City Challenge datasets:** Larger-scale multi-camera traffic and video analytics experiments, subject to dataset access terms and storage capacity.
- **Network conditions:** Controlled latency, bandwidth, packet-loss, and disconnection scenarios using `tc/netem` or a test harness.
- **Resource workloads:** Reproducible CPU, memory, and inference workloads to emulate heterogeneous worker pressure.

Start with a small subset of synchronized camera videos and expand only after the end-to-end pipeline is stable. Check each dataset's licence and access conditions before use.

## 10. Scope and Implementation Priorities

### Essential implementation

- One Head Node and at least two Worker Nodes.
- Automatic worker registration and heartbeat monitoring.
- Local video inference and tracking on workers.
- Compact metadata exchange and global identity association.
- Resource monitoring and a baseline scheduler.
- Network impairment testing and local buffering.
- Basic task recovery and a cluster dashboard.
- Comparison with centralized and independent-edge baselines.

### Advanced extensions

- Predictive resource scheduling.
- Tracking-quality-aware workload priorities.
- Adaptive frame rate, resolution, and model selection.
- Checkpoint-based task migration.
- Raft-based Head Node election and replicated control state.
- Collaborative model partitioning.
- Edge digital-twin forecasting.
- Security and trust monitoring.
- Reinforcement-learning-based scheduling after reliable baselines are established.

The advanced features should be added incrementally. The project should first demonstrate reliable distributed edge execution before introducing more complex optimization algorithms.

## 11. Expected Outcomes

- A working hierarchical edge computing cluster using multiple laptops.
- A Head Node orchestration service and independent Worker Node agents.
- Distributed local video inference and collaborative multi-camera tracking.
- Predictive resource monitoring and adaptive task scheduling.
- Connectivity-aware metadata buffering and synchronization.
- Worker recovery and fault-tolerant Head Node election.
- An interactive dashboard / digital twin of the edge cluster.
- Reproducible experiments comparing latency, tracking quality, bandwidth, resource utilization, and resilience.
- Technical documentation and a final project report describing the design, implementation, limitations, and experimental results.

---

## Project Status

**Proposed / under development.** This README describes the intended architecture and research direction. It does not claim that the listed modules or performance improvements have already been implemented or experimentally verified.
