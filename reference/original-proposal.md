# ORBIT-EDGE

> **A Self-Organizing Hierarchical Edge Computing Framework for Autonomous Resource Orchestration, Collaborative Multi-Camera Analytics and Fault-Tolerant Execution**
>
> **Discover. Predict. Collaborate. Adapt. Recover.**

**Document status:** Proposed architecture, feature specification and implementation roadmap. This README describes the intended system, not an already implemented or benchmarked product. Numerical thresholds, timing examples and deployment configurations are starting assumptions to be calibrated experimentally.

## Table of contents

1. [Project overview](#1-project-overview)
2. [Problem statement](#2-problem-statement)
3. [Objectives and scope](#3-objectives-and-scope)
4. [Architecture](#4-architecture)
5. [Deployment and scalability](#5-deployment-and-scalability)
6. [Nine core modules](#6-nine-core-modules)
7. [Intelligent orchestration algorithm](#7-intelligent-orchestration-algorithm)
8. [End-to-end workflows](#8-end-to-end-workflows)
9. [ORBIT-EDGE Command Center](#9-orbit-edge-command-center)
10. [Chaos Lab](#10-chaos-lab)
11. [Benchmark Lab and research evaluation](#11-benchmark-lab-and-research-evaluation)
12. [Communication and data design](#12-communication-and-data-design)
13. [Security and privacy](#13-security-and-privacy)
14. [Technology stack](#14-technology-stack)
15. [Repository structure](#15-repository-structure)
16. [Deployment plan](#16-deployment-plan)
17. [Implementation roadmap](#17-implementation-roadmap)
18. [Testing and acceptance criteria](#18-testing-and-acceptance-criteria)
19. [Live demonstration](#19-live-demonstration)
20. [Team allocation](#20-team-allocation)
21. [Risks, limitations and trade-offs](#21-risks-limitations-and-trade-offs)
22. [Expected outcomes and academic relevance](#22-expected-outcomes-and-academic-relevance)
23. [Definition of done](#23-definition-of-done)

---

## 1. Project overview

ORBIT-EDGE converts a collection of heterogeneous laptops into a self-organizing, intelligent distributed edge infrastructure. A laptop executes the ORBIT agent, registers its resources, and becomes a Worker Node; eligible machines also participate in a replicated control plane that elects an active Head Controller.

Each camera-connected worker performs AI object detection and tracking close to the data source. Workers exchange compact tracking metadata to associate identities across camera views and anticipate upcoming computational demand. The Head Controller monitors cluster-wide CPU, GPU, memory, network conditions, workload queues and inference performance. It predicts overload and selects whether to continue locally, adapt inference, offload selected tasks, or reassign an entire eligible workload.

When connectivity degrades, workers continue local processing, persist important events, and synchronize upon reconnection. If the Head fails, surviving voting members elect a replacement whenever a majority remains. The cluster can expand dynamically as new authenticated laptops join, and shrink gracefully as machines leave.

A browser-based **ORBIT-EDGE Command Center** visualizes live infrastructure, lets authorized users manage the cluster, explains orchestration decisions, runs controlled failure scenarios, and compares the proposed approach with simpler computing architectures.

The main project is **the intelligent edge framework**. Collaborative multi-camera analytics is its primary demonstration workload, not the entire scope of the system. No cloud service is required for core operation after software and models are installed.

### 1.1 Design philosophy

| Principle | Meaning in ORBIT-EDGE |
|---|---|
| Self-organizing | Nodes discover and register themselves; leadership can change |
| Self-aware | Nodes publish capabilities, telemetry, connectivity and queue state |
| Predictive | Resource trends and camera context inform decisions before congestion |
| Collaborative | Workers exchange metadata and handle eligible tasks for peers |
| Adaptive | Inference quality and workload placement respond to conditions |
| Self-healing | Failures trigger recovery or safe degraded operation |
| Explainable | The UI records why decisions occur and whether they worked |
| Measurable | Every claimed benefit is evaluated against baselines |

## 2. Problem statement

Continuous camera streams produce substantial computational and communication demands. In a centralized deployment, all streams compete for a common server and network path. A central bottleneck can increase response time, and a server outage may interrupt every stream. Independent edge devices improve locality, but a low-performance device can become overloaded while another nearby laptop has unused capacity. Independent devices also have difficulty preserving useful context across camera boundaries.

Static hierarchical architectures provide coordination but may not react effectively to changing resource availability, node mobility, network congestion, heterogeneous hardware, or controller failure.

**Research question:** How can a heterogeneous, hierarchical edge cluster autonomously allocate computational resources, collaborate across camera views, adapt to changing demand and remain useful during failures, while controlling latency and communication overhead?

### 2.1 Proposed solution

- Execute video processing near each camera rather than sending every raw frame upstream.
- Discover nearby compute capacity and make it available to the cluster.
- Predict resource overload and make proactive scheduling decisions.
- Coordinate camera handovers using movement and appearance metadata.
- Dynamically adjust processing cost and share selected workloads.
- Maintain local operation through disconnections and recover coordinated operation with consensus.
- Expose these mechanisms through an interactive dashboard and reproducible experiments.

## 3. Objectives and scope

### 3.1 Research and engineering objectives

1. Build a real LAN-connected cluster of heterogeneous laptop-based edge devices.
2. Implement authenticated node discovery, registration, monitoring and dynamic membership.
3. Develop resource forecasting and a multi-objective scheduling strategy.
4. Enable adaptive inference and fine-grained collaborative task offloading.
5. Maintain cross-camera identity associations and predict likely camera handovers.
6. Support workload reassignment and application-level checkpoint recovery.
7. Buffer and reconcile edge records during intermittent connectivity.
8. Implement quorum-based controller election and replicated orchestration state.
9. Deliver a functional real-time command center with management, visualization and experiment controls.
10. Evaluate latency, throughput, bandwidth, resource efficiency, tracking quality and fault recovery against appropriate baselines.
11. Test horizontal scaling with variable node counts and concurrent dashboard users.
12. Document the trade-offs and limitations of the approach rather than assuming universal improvements.

### 3.2 In-scope features

The nine original modules remain the organizing structure. The signature features are predictive camera handover, edge rescue, intelligent sleep/wake, collaborative verification, dynamic expansion, explainable scheduling, self-healing, offline synchronization, and live chaos and benchmark demonstrations. Security, priority scheduling and operational controls support these modules.

### 3.3 Scope boundaries

- No requirement for cloud processing, Kubernetes, blockchain, federated learning, reinforcement learning or custom consensus from scratch.
- No requirement for facial recognition, biometric identity, or long-term person monitoring. A global ID is an ephemeral object-track identifier, not a real-world identity.
- No promise of transparent operating-system live migration of arbitrary applications.
- A 2D digital twin is the primary visualization. Optional 3D, full what-if simulation and advanced energy optimization are stretch goals.
- The system targets a controlled academic prototype, not safety-critical or production-scale surveillance.

## 4. Architecture

### 4.1 Hybrid hierarchical architecture

```mermaid
flowchart TB
    UI["ORBIT-EDGE Command Center"]
    UI <-->|REST and WebSocket| H["Active Head Controller"]
    H <-->|Committed state and leadership| R["Replicated control plane / quorum"]
    H <-->|Telemetry and commands| W1["Worker 1"]
    H <-->|Telemetry and commands| W2["Worker 2"]
    H <-->|Telemetry and commands| W3["Worker N"]
    W1 <-->|Metadata and eligible tasks| W2
    W2 <-->|Metadata and eligible tasks| W3
    W1 <-->|Peer communication| W3
    C1["Camera / stream A"] --> W1
    C2["Camera / stream B"] --> W2
    C3["Camera / stream N"] --> W3
    W1 --- S1["Local store"]
    W2 --- S2["Local store"]
    W3 --- S3["Local store"]
```

The Head is a **logical role**, not a permanently assigned laptop. Control-plane voters may be colocated with worker agents; leadership does not create a second physical machine. A device can run both roles if its resources permit. Capacity calculations count each physical device once and reserve resources for control-plane services.

| Architectural style | Where it appears |
|---|---|
| Centralized coordination | Active Head makes cluster-wide scheduling decisions |
| Hierarchical | Head-to-worker monitoring and orchestration |
| Decentralized execution | Workers perform local inference and maintain local state |
| Peer-to-peer | Workers exchange handover metadata and selected task inputs/results |
| Distributed control | Replicated state and quorum-based leadership |
| Autonomous edge | Local work continues without Internet or controller connectivity |

### 4.2 Planes and layers

| Plane | Responsibilities |
|---|---|
| Physical/data source | Laptop webcams, phone/IP camera streams, prerecorded test streams |
| Data/execution | Capture, detection, tracking, preprocessing, prediction, task execution |
| Peer collaboration | Handover events, selected crops/frames, inference results, peer health |
| Control | Membership, telemetry, forecasting, scheduling, leases, policies and recovery |
| Persistence | Worker outbox and checkpoints; replicated authoritative control state; historical metrics |
| Presentation | Command Center, live topology, camera views, experiments and reporting |

Routine telemetry flows upward, scheduling/configuration commands flow downward, and selected metadata/task data flows laterally. Raw video is not routinely centralized; explicit dashboard previews, baseline experiments and selective task offloading may transfer some visual data and must be included in bandwidth accounting.

### 4.3 Node responsibilities

**Head Controller**

- Maintain authenticated membership, capabilities and health.
- Collect fresh telemetry and predict overload.
- Maintain workload inventory, task ownership and assignment epochs.
- Decide placement and adaptive policies; coordinate migration and handovers.
- Store authoritative committed cluster state and leadership terms.
- Aggregate global tracking events, metrics and scheduling explanations.
- Expose management APIs and real-time events to the dashboard.
- Do not become the sole execution dependency for all local video streams.

**Worker Agent**

- Discover the cluster, authenticate and report capabilities.
- Capture and process assigned streams.
- Maintain local tracking state, queues, models and resource telemetry.
- Accept tasks within resource/lease limits and return correlated results.
- Exchange metadata with approved peers.
- Maintain an offline outbox and checkpoint records.
- Adapt inference within permitted local policies when disconnected.
- Reconcile state and acknowledge commands when connected.

**Control-plane voters**

- Maintain a consistent membership and replicated key/value control state.
- Agree on a single authoritative Head with a lease/election mechanism.
- Reject stale leadership commands using leadership epochs and fencing.
- Preserve last committed assignments and policies.

**Command Center**

- Uses authenticated REST operations and a WebSocket event stream.
- Displays the real cluster rather than inventing status.
- Reconnects to a discovered active Head or stable proxy endpoint.
- Shows when data is stale, disconnected or simulated.
- Can close without stopping the cluster.

## 5. Deployment and scalability

### 5.1 Deployment configurations

| Configuration | Suggested setup |
|---|---|
| Development | Multiple logical agents on one laptop using distinct IDs, ports and prerecorded streams; not equivalent to physical-network evaluation |
| Minimal demonstration | Three physical laptops, three control-plane voters, one elected Head; workers may share Head hardware |
| Standard | One active Head role and three or more physical devices executing workloads; ideally four laptops |
| Heterogeneous | CPU-only and GPU-capable laptops, different RAM, power and connectivity |
| Expanded | Five or more workers with variable cameras and benchmark workloads |
| Multi-user | Several authenticated dashboard viewers/operators using the same cluster state |

### 5.2 Joining and leaving

A new laptop connects to the authorized LAN, starts an installed agent, discovers the cluster via mDNS or a configured bootstrap endpoint, authenticates, receives a unique persistent node ID if needed, publishes capabilities, runs a bounded inference benchmark, sends a first heartbeat, and becomes schedulable after validation. The dashboard updates automatically. The scheduler redistributes suitable work only when beneficial, taking migration overhead into account.

Planned removal transitions a node to draining, rejects new work, finishes or reassigns eligible work, flushes events, then unregisters. An unexpected departure is marked suspected and eventually offline; accessible workloads are reallocated subject to ownership rules.

### 5.3 Dynamic UI scaling

Use a node registry and graph data derived from actual membership, not fixed arrays or hardcoded camera counts. Render topology nodes and edges dynamically; offer zoom, pan, fit, filtering and grouping. Camera grids reflow as streams appear or disappear. Metrics, capacity and assignment counts are recalculated from live nodes. Distinguish compute-node count, voting-member count, camera count, dashboard user count and active workload count.

Adding a **dashboard user** increases API/WebSocket load, not worker capacity. Adding a **compute laptop** contributes resources only after agent registration. Adding a **camera** adds a data source and typically increases processing demand. These events have different effects.

### 5.4 Scaling policies

- Aggregate CPU capacity using benchmark-weighted compute capability, not unweighted percentage averages.
- Reserve capacity for local capture, tracking, system processes and control-plane services.
- Use bounded queues and backpressure when demand exceeds supply.
- Poll or push telemetry at configurable intervals; aggregate history for long-running views.
- Send full topology snapshots on connect, then deltas; recover gaps by resnapshotting.
- Reuse a server-side telemetry stream for viewers rather than polling each worker per browser.
- Subscribe to camera previews on demand; limit FPS and concurrent previews.
- Keep peer connections demand-driven rather than establishing unnecessary full-mesh data transfer for large clusters.
- Separate ordinary worker membership from consensus voter membership; new workers do not automatically become voters.
- Measure scaling at 1, 2, 3, 4 and 5+ workers where equipment allows; increasing nodes does not guarantee linear speedup.

## 6. Nine core modules

### 6.1 Module 1 — Hierarchical Edge Cluster Manager

**Purpose:** Establish the Head-Worker cluster and manage it dynamically.

**Features:** node discovery, authenticated registration, hardware discovery, capability profiling, health checks, heartbeat monitoring, dynamic membership, graceful removal, peer directory, role assignment and dynamic topology.

**Operating flow:**

1. Agent starts with a persistent node identity, endpoint and cluster bootstrap information.
2. Discovery identifies the active cluster; administrator enrollment or a scoped join token authenticates the agent.
3. Worker advertises OS, CPU architecture, logical cores, memory, GPU, supported execution providers, model availability, cameras, network endpoint, software version and power status where available.
4. Optional bounded benchmark measures model inference throughput and latency on that specific device.
5. The Head validates compatibility, records the worker and grants a heartbeat session.
6. Heartbeats and telemetry update the live registry.
7. The scheduler considers only healthy, compatible and non-draining workers.
8. Membership events update the dashboard and inform placement decisions.

**Node states:** discovering → authenticating → registering → active; active → pressured/degraded/draining/suspected/offline; recovery → reconciling → active. Health, role and workload state are separate fields.

**Outputs:** node registry, discovered camera inventory, connectivity graph, capability profile, role/health events, available capacity.

**Acceptance:** start a new authorized agent without restarting the Head; it appears in the UI and can receive suitable tasks. Invalid credentials must fail enrollment.

### 6.2 Module 2 — Intelligent Resource Monitoring

**Purpose:** Provide accurate, timely visibility into hardware, networking and application behavior.

| Metric | Example source | Use |
|---|---|---|
| CPU utilization and logical cores | psutil / OS | Estimate processing pressure |
| Available RAM / process memory | psutil | Avoid memory-exhausting placements |
| GPU utilization / VRAM | NVML or supported platform APIs | Accelerator-aware scheduling |
| Temperature | Supported OS/hardware sensors | Detect thermal pressure |
| Battery / AC power | psutil or OS | Optional battery-aware policy |
| Network RTT and recent transfer rate | Application probes / interface counters | Offloading cost and connectivity |
| Queue depth and waiting time | Task executor | Forecast congestion |
| Inference latency and processed FPS | Model runtime | Application-level QoS |
| Frame drops and deadline misses | Capture/execution pipeline | Detect degraded processing |
| Model and checkpoint availability | Worker registry | Estimate setup and transfer cost |

Telemetry includes node ID, sample timestamp, sequence, supported metric flags and freshness. Missing GPU/temperature measurements must appear as unavailable, never as an invented zero. Use short-window rolling averages, utilization trends, P50/P95 latency, and history aggregation. An illustrative starting interval is 1–2 seconds for telemetry, with configurable heartbeat interval and timeouts.

The Head distinguishes resource pressure from network delay, and distinguishes a missing heartbeat from confirmed process death. The dashboard shows current values, history, forecast bands, capacity and alerts. Mark stale data when samples stop. Avoid excessive probes competing with inference.

**Acceptance:** real resource usage changes during a controlled load test and is reflected in the dashboard; unavailable sensors and disconnected nodes are visibly distinguished.

### 6.3 Module 3 — Predictive Resource Orchestration

**Purpose:** Predict upcoming bottlenecks and make context-aware scheduling decisions.

**Inputs:** telemetry history, hardware profile, pending workload, arrival rates, measured task costs, deadlines, priorities, network cost, model availability and predicted camera activity.

**Features:**

- Predict near-future resource pressure using a lightweight EWMA, trend regression or comparable forecasting model.
- Detect queue growth, projected deadlines and resource shortages before severe congestion.
- Compare candidate workers with a multi-objective score.
- Consider local execution, adaptive configuration, partial offloading and full task reassignment.
- Reserve capacity instead of oversubscribing resources with simultaneous assignments.
- Pre-activate a nearby worker when a likely cross-camera event predicts upcoming demand.
- Support automatic and manual scheduling modes; validate manual requests against health and capacity constraints.
- Prioritize urgent tasks and apply fair bounded queues to background tasks.
- Record why each decision was taken, candidate scores, estimated cost, action and measured outcome.
- Avoid oscillation with hysteresis, cooldown and minimum expected benefit.
- Restore workloads when beneficial, not simply whenever the original worker becomes healthy.

**Decision outputs:** keep local, change local inference profile, offload selected work, reassign workload, defer lower-priority work, or explicitly report insufficient capacity.

The main research hypothesis is that predictive and context-aware decisions reduce latency or deadline misses under dynamic conditions relative to static or purely reactive placement, without excessive communication or quality loss. It is a hypothesis, not a guaranteed result.

**Acceptance:** a gradually increasing controlled workload produces a recorded forecast and an appropriate action before or during pressure; experiments compare the result to reactive scheduling with the same workload.

### 6.4 Module 4 — Adaptive Edge Inference Engine

**Purpose:** Maintain useful video analytics across heterogeneous hardware and variable demand.

Processing pipeline:

```mermaid
flowchart LR
    C[Camera capture] --> B[Bounded frame buffer]
    B --> P[Preprocessing]
    P --> D[Object detector]
    D --> T[Local tracker]
    T --> E[Tracking events]
    T --> V[Annotated preview]
    M[Adaptive policy] -.-> B
    M -.-> P
    M -.-> D
```

- Capture webcam, RTSP/HTTP stream or prerecorded test video using an interchangeable source adapter.
- Run a lightweight object detection model, e.g. a nano-sized YOLO family model, with CPU/GPU backend selected from device capabilities.
- Track detections in successive frames using ByteTrack or another suitable tracker.
- Support configurable model variant, input resolution, inference interval, capture/preview FPS, batch size where appropriate and queue limit.
- Distinguish capture FPS, processed FPS and display FPS.
- Drop stale frames rather than letting a live queue grow without bound; record dropped-frame counts.
- Continue lightweight tracking between detector updates using the applicable tracking method; make confidence/quality limits visible.

**Adaptive operating modes:**

| Mode | Trigger | Action (illustrative, tune per hardware) |
|---|---|---|
| Standby | Quiet camera | Low-frequency detection; e.g. 2–5 FPS |
| Prepare | Likely incoming object | Preload model, reserve capacity, increase detection frequency |
| Active | Object present | Normal profile, e.g. 10–15 processed FPS |
| High demand | Multiple objects / priority event | Use higher processing frequency if capacity permits |
| Resource constrained | Queue or thermal pressure | Lower resolution/frequency, select lighter model, offload eligible live work |
| Offline | Head unreachable | Continue with bounded preauthorized local policy |

Idle/sleep means reducing processing, not shutting down all detection and risking missed arrivals. Adaptive decisions preserve a configurable minimum quality profile. Measure how FPS/resolution changes impact tracking and detection accuracy.

**Acceptance:** a worker switches between profiles based on activity or resource pressure, with actual profile settings and processed FPS visible in the UI.

### 6.5 Module 5 — Collaborative Multi-Camera Analytics

**Purpose:** Enable multiple edge cameras to cooperate without continuously centralizing full video streams.

**Local detection/tracking:** every camera worker produces local track IDs, class labels, bounding boxes, timestamps and motion estimates. Local track IDs are namespaced by camera, worker and tracker session to avoid collisions.

**Global association:** use camera topology, timing windows, object class, appearance descriptors and movement direction to associate local tracks across cameras. Global IDs are transient identifiers. For the first demonstration, use marked objects or controlled camera overlap; non-overlapping association is an advanced case.

**Suggested algorithm:**

1. Configure camera zones and feasible transitions (e.g. A → B, B → C).
2. Detect an object locally and maintain its local trajectory.
3. When approaching an exit or likely camera transition, generate a handover candidate containing a timestamp, local/global reference, class, motion estimate and compact appearance descriptor.
4. Notify likely next camera workers directly and report event to the Head when available.
5. The receiving worker prepares its model/profile and reserves a bounded amount of resources for the predicted arrival window.
6. When an object appears, compare appearance similarity, class consistency and feasible travel time.
7. Resolve competing candidates using a gated matching strategy; show confidence and leave uncertain matches unresolved rather than forcing a merge.
8. Attach a global ID when accepted; update the object's history and release unused reservations after expiration.
9. If late evidence arrives, append a correction or alias mapping with versioned history.

**Predictive handover:** a simple velocity/zone-exit estimate plus learned or configured inter-camera transition times is sufficient initially. A future-camera prediction is uncertain, not a known future trajectory. Use calibrated camera topology; do not treat image coordinates from different cameras as global coordinates unless calibration exists.

**Collaborative verification:** when a low-confidence detection meets a configured policy, request a peer with a suitable stronger model to classify a selected crop/frame. Correlate responses with the original task and frame timestamp. A second higher model confidence does not prove correctness; compare verification accuracy experimentally. Use timeouts, bounded requests and privacy controls.

**Metadata versus video:** normal traffic carries compact events and optional appearance descriptors; selected visual inputs are transferred only for approved verification/offloading or a subscribed preview. If a stream is not accessible during a device failure, mark it unavailable instead of claiming full recovery.

**Outputs:** detections, local/global tracks, association confidence, camera transitions, possible future zone, handover notifications, missed or unresolved matches, preview overlays and journey timelines.

**Acceptance:** an approved test object moves across camera zones; the UI displays correct associations where supported, predicted handovers, actual arrivals and uncertainty. Evaluate both correct and incorrect matches.

### 6.6 Module 6 — Dynamic Workload Migration and Edge Rescue

**Purpose:** Relieve overloaded devices and recover eligible work following failures.

Distinguish three actions:

| Mode | Definition | Example |
|---|---|---|
| Task offload | Send a bounded task and receive its result | Worker A captures and tracks; Worker B detects on selected frames |
| Workload reassignment | Move ownership of future work | A network-accessible stream is reassigned to Worker B |
| Checkpoint-assisted migration | Restore application-level state at destination | Resume tracker/job state from a supported checkpoint and new ownership epoch |

**Edge rescue workflow:**

1. Source reports queue growth or predicts overload.
2. Head evaluates deadline, network cost, model availability and expected benefit.
3. Destination reserves resources and verifies compatible model/runtime.
4. Source continues capture/lightweight tracking where appropriate.
5. Send selected frames or batches with task ID, frame sequence, expiry and assignment epoch.
6. Destination executes within resource limits and returns detection results.
7. Source rejects obsolete results and reconciles valid results with tracking state.
8. Compare actual latency, queue change and bandwidth against forecast.
9. When pressure resolves, stop or reduce offloading after a cooldown.

For full reassignment: prepare destination, prewarm model, save supported checkpoint, quiesce source if reachable, commit a new authoritative ownership epoch, activate destination, verify progress, and release resources. On failure, retry safely or roll back through a new committed epoch. A lost source may not provide a final checkpoint; recovery uses last durable state. Stateful tracker migration may be limited to serialized track summaries and can cause temporary ID switches. Docker containers provide reproducibility; they do not automatically migrate live in-process state.

Avoid duplicate authoritative execution through ownership leases, epochs and idempotent completion records. Isolated workers can continue preauthorized local inference, but cannot claim conflicting global ownership. Always account for data-source reachability, network transfer and model initialization.

**Acceptance:** impose load on one worker; an eligible peer produces real results for offloaded tasks, and the dashboard records task lifecycle, transfer volume, latency and before/after queue pressure. A physically failed built-in webcam remains unavailable.

### 6.7 Module 7 — Connectivity-Aware Synchronization

**Purpose:** Continue useful local operation during network degradation and reconcile records after recovery.

- Monitor RTT, recent failures, connectivity and outbox backlog.
- Prioritize heartbeats, critical handover events and control acknowledgments over routine telemetry and previews.
- Reduce preview frequency / batch noncritical telemetry under congestion.
- Allocate a bounded durable SQLite outbox for tracking events and supported checkpoints.
- Include unique event ID, node/session ID, sequence, capture time, event type and schema version.
- Send events with acknowledgement and retry/backoff; use at-least-once delivery with idempotent ingestion.
- Preserve order per producer where needed; do not assume perfectly synchronized clocks or global ordering.
- Use timestamp uncertainty and clock offset estimates in camera association.
- Recover by authenticating, fetching current assignment/policy epochs, uploading pending events in bounded batches, deduplicating, resolving identity aliases, and confirming durable receipts.
- Mark missing or expired events and outbox retention limits; do not silently discard important data.
- Store temporary local tracks while offline and reconcile into global identities where evidence permits.

The worker remains autonomous only within its local policy and valid leases. It cannot create new global assignments when isolated. Complete identity continuity across a communication gap is not guaranteed.

**Acceptance:** interrupt a worker's cluster communication while leaving camera capture running. Show ongoing local inference, outbox growth, reconnection, acknowledged replay, deduplication and any unresolved tracks.

### 6.8 Module 8 — Fault-Tolerant Cluster Management

**Purpose:** Eliminate dependence on a permanently fixed Head and maintain safe coordinated execution.

Use an established Raft-backed service such as etcd for durable consensus. Use a supported lease/election mechanism to elect the *application Head*; this is distinct from etcd's internal Raft leader. Store authoritative membership/policy/assignment state in replicated key/value records with compare-and-swap transactions. Do not put raw video and every telemetry sample in the consensus log.

**Suggested topology:** three voters on separate physical laptops (one failure tolerated if two remain available); five voters for larger experiments. Ordinary workers can join dynamically without modifying voting membership. Membership changes are administrative, controlled operations.

**Failure recovery:**

1. Primary Head process or machine becomes unavailable.
2. Workers detect missed heartbeats and continue permitted local work.
3. Leadership lease expires or is lost; eligible controllers compete via the quorum-backed election mechanism.
4. With a surviving majority, one obtains the next leadership epoch.
5. New Head loads committed registry, assignments and policies.
6. Reconcile actual workers, renew valid leases and resume scheduling.
7. Publish Head-change event; command center reconnects and refreshes its snapshot.
8. Old Head returns as a nonleader, synchronizes and cannot issue stale commands.

Without a majority, globally consistent management pauses. Local owned workloads continue as allowed; the UI must show degraded control availability rather than fake a successful election. Workers enforce monotonic fencing epochs and reject obsolete commands. Replicate configuration and assignment state, not necessarily every byte of historical metrics; identify data retained only locally.

**Recovery Center:** display voting members, reachable quorum, leadership epoch, current Head, last heartbeat, election state, incident duration, affected jobs and recovery timeline.

**Acceptance:** stop the active Head on a three-voter cluster; verify a single replacement, committed-state continuity and ongoing worker inference. Isolate the majority and verify lack of unsafe global mutations. Restore former Head and verify no split-brain.

### 6.9 Module 9 — Edge Digital Twin and Monitoring Dashboard

**Purpose:** Provide a continuously synchronized representation of actual edge infrastructure, plus an operational interface for control and experimentation.

The digital twin's topology, nodes, camera sources, workload assignments, resource readings, links and recovery events are derived from live observations. It tracks both desired and observed state and displays timestamps/freshness. Optional what-if predictions use an explicitly separate simulation model so simulated readings never look like physical observations.

Primary capabilities: real-time browser UI, dynamic topology, selectable node details, historical and predicted metrics, camera previews, global object journeys, migrations, decision explanations, failure timelines, experiment controls, baseline comparisons and audit logs.

Detailed screen specification appears in Section 9.

**Acceptance:** all node changes, actual task transitions, metrics and failure states reflect real backend events. Closing a dashboard does not interrupt execution. Multiple viewers receive consistent snapshots and event updates.

## 7. Intelligent orchestration algorithm

### 7.1 Candidate filtering

Represent each task using type, input size/source, required model/version, resource requirements, preferred execution backend, deadline, priority, state/checkpoint constraints, privacy policy and estimated execution cost.

Remove candidates that are unauthenticated, offline, stale, draining, incompatible, missing required memory/model access, unable to reach the source when required, or prohibited by privacy policy. A strong GPU is not useful if the task cannot be delivered before its deadline.

### 7.2 End-to-end cost estimate

For candidate worker i:

```text
T_total(i) = T_prepare(i) + T_send(i) + T_queue(i)
           + T_execute(i) + T_return(i) + T_commit(i)
```

Estimate transfer time from message bytes, measured recent throughput and RTT; estimate queue and execution delay from observed task performance. Include model loading and checkpoint overhead only when needed. For local execution, omit network transfers. Use uncertainty margins for stale/noisy measurements.

### 7.3 Multi-objective selection

One proposed normalized score:

```text
S(i) = w1 * CPU_headroom(i)
     + w2 * RAM_headroom(i)
     + w3 * acceleration_fit(i)
     + w4 * bandwidth_fit(i)
     + w5 * model_readiness(i)
     - w6 * estimated_latency(i)
     - w7 * queue_pressure(i)
     - w8 * migration_cost(i)
     - w9 * predicted_resource_pressure(i)
     - w10 * optional_energy_or_thermal_penalty(i)
```

Normalize factors to comparable ranges; use nonnegative configurable weights and explain each factor in the UI. Avoid double-counting correlated features where possible. Hard constraints precede scoring. A deadline that cannot be met by any candidate produces a degraded-quality or rejected/deferred outcome, not a fabricated successful placement.

### 7.4 Prediction and adaptation

Start with EWMA and a linear trend over recent samples for queue depth, CPU and inference latency. Use forecasts with a configurable horizon (e.g. 10–15 seconds) and compare forecast errors against simple persistence. Incorporate context signals such as motion approaching an adjacent camera and expected arrivals into the workload forecast. Keep reservations small and time-limited.

A suggested policy uses two thresholds and a dwell period, e.g. predicted sustained pressure above 85% triggers evaluation; dropping below 65% releases adaptation after a cooldown. These are illustrative, not universal limits. Fit them to device benchmarks, latency targets and tracking quality.

### 7.5 Decision pseudocode

```text
every scheduling interval:
    read committed assignments and fresh telemetry
    forecast resource pressure and expected camera activity
    update bounded reservations
    for each pending or pressured workload ordered by priority and deadline:
        construct actions: keep-local, adapt-local, offload, reassign, defer
        filter incompatible or unauthorized actions
        estimate end-to-end latency, accuracy trade-off and resource cost
        rank feasible actions using normalized scores
        apply hysteresis, cooldown and minimum improvement checks
        if no acceptable action:
            retain safe local mode or mark workload deferred/degraded
        else:
            reserve capacity transactionally
            commit assignment/policy epoch if ownership changes
            deliver idempotent command
            record reasons and estimates
            verify acknowledgement and actual outcome
    expire obsolete reservations and retry bounded outstanding operations
```

Keep the initial algorithm interpretable and low-overhead. Compare static, reactive and predictive/context-aware policies before considering more complex ML. Do not label the score algorithm as an established novel contribution before reviewing related work.

### 7.6 Example decision record

Illustrative: Worker A queues are growing, measured CPU is 78%, forecast is 96%, and a compatible model is warm on Worker C. Worker C has spare capacity and recent RTT is low. The system chooses bounded selected-frame offloading instead of migrating the camera source. It logs the predicted latency, transfer cost, candidate rejections, quality profile changes, actual outcome and any rollback. Dashboard values shown before an experiment are marked forecasts/example data.

## 8. End-to-end workflows

### 8.1 Normal startup and inference

```mermaid
sequenceDiagram
    participant A as Worker agent
    participant H as Active Head
    participant P as Peer worker
    participant U as Command Center
    A->>H: Discover and authenticate
    A->>H: Register capabilities and camera sources
    H-->>A: Session, configuration and permitted work
    H-->>U: Membership event
    loop Live processing
        A->>A: Capture, detect, track
        A->>H: Heartbeats, telemetry, tracking events
        A->>P: Handover metadata when relevant
        H-->>U: Live metric and topology update
    end
```

### 8.2 Overload and offload

The source sends telemetry; the Head forecasts congestion, identifies a warm compatible worker, commits a reservation, issues an offload policy, and observes selected frame tasks flow directly between the source and destination. Source integrates responses; UI displays transfer directions, workload progress and actual before/after metrics. When network cost rises or the source recovers, the policy may switch back.

### 8.3 Camera handover

Camera A localizes a tracked object near a configured exit; the source publishes an expiry-limited handover hint to cameras B/C. The likely destination increases processing ahead of arrival. When an object appears, the destination gates and scores candidates, records matched or unresolved status, and reports back. UI shows predicted vs actual next camera and association history. An unmatched prediction expires and resources are released.

### 8.4 Offline and reconnect

A worker loses link to the Head or peers, switches to permitted local policy, buffers durable events, and marks the communication status. Other nodes continue unrelated tasks. Upon reconnection it refreshes authoritative state, replays records, reconciles identities and resumes coordination. Dashboard shows last known readings and a synchronization timeline instead of pretending to see an isolated device live.

### 8.5 Head failover

Application Head loses its lease → eligible controllers coordinate through quorum → a new Head obtains leadership/fencing epoch → rereads committed control state → reconciles active workers → publishes leadership change → UI reconnects. If there is no majority, the safe result is local-only operation until quorum recovers.

### 8.6 Workload growth / new laptop

A benchmark or extra camera increases demand. Forecast and scheduler respond by using available local/peer capacity and adaptive settings. A new authenticated laptop joins; its capacity is profiled, its node appears on the graph, and new or migratable tasks may be placed there. The event history explains any rebalance or decision to retain existing assignments.

## 9. ORBIT-EDGE Command Center

### 9.1 UI design direction

Professional infrastructure operations console with a dark charcoal/navy theme (optional light theme), focused typography, useful data-dense tables, readable time-series charts, responsive camera grids, precise statuses and restrained animation. Use a 2D topology with React Flow. Reserve 3D visualization for optional polish.

Proposed layout:

```text
+-------------------------------------------------------------------+
| ORBIT-EDGE    Cluster selector   Head / Quorum   Live / Stale  User |
+-------------------+-----------------------------------------------+
| Overview          | Summary KPIs and alerts                       |
| Live Topology     | +-----------------------+-------------------+ |
| Resources         | | Interactive topology  | Selected node     | |
| Workloads         | | nodes / links / flows | metrics + details | |
| Camera Intelligence|+-----------------------+-------------------+ |
| Object Journey    | Utilization / latency trend charts            |
| Recovery Center   | Active tasks / migrations / recent events     |
| Chaos Lab         |                                               |
| Benchmark Lab     |                                               |
| Event Explorer    |                                               |
| Settings          |                                               |
+-------------------+-----------------------------------------------+
```

Navigation labels can be shortened on smaller displays. Every control must perform a real authorized action or be explicitly disabled with a reason; demo simulations are visibly labeled and kept separate from live data. User permissions are enforced on the server, not only hidden in the UI.

### 9.2 Overview page

**Purpose:** understand infrastructure health in seconds.

- Total registered, active, pressured, draining and offline workers.
- Current Head, leadership epoch, quorum status and controller reachability.
- Cameras available/processing, active tracks and tasks, pending queue.
- Aggregate compute capacity, network throughput, inference FPS and P95 latency.
- Alert panel, recent decisions, live migration count and recovery summary.
- Mini topology, resource trends, recent handovers and workload distribution.
- Controls: time range, cluster/scope filter, automatic/manual policy selection (authorized), pause/resume UI animation, refresh/resync.

Use tooltips defining metrics and distinguishing forecast, observed, last-known and simulated values.

### 9.3 Live Topology

Signature attraction: a **living infrastructure map** generated from the runtime registry.

- Nodes for physical laptops, role badges and camera attachments; one physical machine must appear once even if it is Head and worker.
- Head-to-worker control links and actual active peer communication links.
- Zoom, pan, fit, grouping, selection, filters and optional layout choices.
- Node color/status: healthy green/teal, pressure amber, disconnected red, Head purple accent; combine colors with text/icons for accessibility.
- Link thickness or labels show measured traffic/RTT; directional animations indicate actual events, not continuous fake traffic.
- Node detail drawer: ID/name, endpoints (authorized), specs, OS/agent version, capabilities, benchmark, CPU/RAM/GPU, temperature/battery if supported, inference settings, queues, cameras, events and last heartbeat.
- Actions: request profile refresh, drain node, assign compatible task, set allowed policy, view logs; destructive/test actions require confirmation and permissions.
- New nodes/streams appear automatically and departed nodes transition to offline/drained state without source-code changes.

### 9.4 Resource Intelligence

- Live CPU, RAM, GPU/VRAM, network RTT/throughput, thermal and battery metrics by device.
- FPS, inference duration, queue depth, deadline misses and dropped frames.
- Actual and forecast curves with clear boundary at current time and optional uncertainty.
- Pressure alerts, forecast horizon, predicted time to threshold, comparison across nodes.
- Model readiness and resource capacity heatmap; unavailable or stale metrics are labeled.
- Scheduler's recommended action and its explanation; predicted improvement vs measured outcome.
- Time-window selection, node filter, metric overlay, threshold configuration and export.

### 9.5 Workload Orchestration

- Task table: task ID, camera/source, type, priority, deadline, model, owning worker, state, creation/start/completion times, attempts and assignment epoch.
- Per-worker queues and allocations; filters for priority, type, node and state.
- Workload action options: create/submit authorized test task, pause/cancel where safe, adjust priority, request manual reassignment/offload, enable auto mode.
- Candidate suitability view: score breakdown, incompatible nodes and rejection reasons.
- Migration visualizer: source/destination, current phase (prepare/reserve/checkpoint/transfer/commit/activate/verify), progress from actual events, bytes transferred, elapsed time, downtime, before/after queue/latency, error or rollback.
- Activity panel of scheduler decisions; immutable decision ID and linked task/event records.

### 9.6 Camera Intelligence

- Responsive grid of available cameras; larger focused view on selection.
- On-demand annotated preview with object class, bounding boxes, local/global track ID, confidence and timestamp.
- Camera health, source availability, capture FPS, processed FPS, preview FPS, resolution, model and current operating mode.
- Controls: subscribe/unsubscribe preview; configure approved source, start/stop processing, set allowed inference profile, reset tracking session with confirmation.
- Highlight handover notifications, low-confidence verification and predicted preparation events.
- Bandwidth-saving preview limits, privacy redaction if needed, clear stale/disconnected display; full raw video need not be retained.

### 9.7 Object Journey

- Select an active or recent global track identifier.
- Show ordered camera visits, times, association confidence, previous/next zones, local track IDs and possible next camera.
- Simple zone/camera map with observed movement and explicitly distinguished predicted routes; no claim of 3D world coordinates without calibration.
- Timeline of handover hint, preparation, arrival, association, expiry, verification and possible correction.
- Display unresolved matches, multiple candidates, ID switches and offline records distinctly.
- Filter by camera, object class, track/session and time range.

### 9.8 Recovery Center

- Current Head, election/lease state, leadership epoch and voter health.
- Reachable quorum count and degraded/no-majority state.
- Incident history: suspect detection, failure/unavailability, election, leader change, reconciliation and restoration.
- Affected tasks/data sources, available alternatives, recovery time, failed/rolled-back operations.
- Offline buffer depth, replay acknowledgments, duplicates eliminated, remaining backlog and synchronization errors.
- Distinguish planned shutdown, network isolation, process crash and data-source failure when evidence permits.
- No unsafe force-election button or automatic claim of failure recovery without verified status.

### 9.9 Chaos Lab

Real controlled tests for approved lab devices; see Section 10. Provide scenario cards, target picker, intensity/duration bounds, confirmation, current experiment state, before/after metrics, stop/restore control and recovery timeline. Tests should never be hidden behind purely visual mock changes.

### 9.10 Benchmark Lab

- Select execution strategy, reproducible video fixture, camera count, worker count and workload profile.
- Run experiment with parameters, warm-up, repetitions and metric collection.
- Compare distributions rather than only best-run values.
- Charts for latency (P50/P95), throughput, transfer volume, tracking quality, CPU/GPU, queue pressure, recovery time and scaling curves.
- Record run ID, topology, model, date, config, baseline, random seed if applicable and failures.
- Export CSV/JSON plus environment metadata for report and plots.
- Keep illustrative UI samples separate from measured runs.

### 9.11 Event Explorer

- Real-time event stream with timestamp, severity, event type, source node, task/track/incident ID and structured details.
- Search, filter, sort, pause scrolling, inspect related events, export authorized logs.
- Correlation IDs connect a forecast, decision, command, migration and verification.
- Show dropped/gapped event indicators and reconnect/resync status.
- Audit log separate from ordinary telemetry and accessible only to authorized users.

### 9.12 Cluster Settings

- Cluster identity and authorized bootstrap endpoints.
- Enrollment, worker role information and approved cameras.
- Scheduling policy weights, forecast horizon, deadlines, priority and quality limits.
- Heartbeat intervals, timeout policies, queue and outbox limits, preview and retention settings.
- Automatic/manual mode, model/profile inventory, benchmark settings.
- User roles, permissions, node credential rotation/revocation, audit history.
- Optional energy/thermal policy if sensor support exists.
- Version configuration changes and validate inputs.

### 9.13 Real-time frontend behavior

Initial load retrieves an authenticated snapshot and stream sequence, then consumes WebSocket updates. Handle reconnect with backoff and resnapshot on gaps. Command buttons show submitting/accepted/running/succeeded/failed based on correlated server events. Never show a migration completed just because an HTTP request was accepted. Handle loading, empty, error and stale-data states. Support read-only demonstration users, prioritize charts/readability, and avoid overwhelming viewers with raw log noise.

**Optional digital twin what-if view:** let users model a candidate worker failure, workload spike or added capacity with a separately labeled simplified capacity estimator. A what-if prediction does not apply changes until an authorized action is requested. Keep it optional if implementing actual control and benchmarking consumes time.

## 10. Chaos Lab

### 10.1 Test scenarios

| Scenario | Bounded test action | Expected response | Evidence |
|---|---|---|---|
| Gradual CPU overload | Start controlled CPU stress on test agent | Forecast pressure, adapt/offload | Forecast, CPU, queue, latency and tasks |
| Memory pressure | Allocate limited test memory under a safe cap | Reject costly tasks, adapt or reassign | Available RAM, action log |
| Network delay | Add application-level test delay or approved Linux network impairment | Favor local processing, adjust traffic | RTT, bytes and deadline misses |
| Packet loss / link outage | Apply bounded test impairment | Retry, buffer, prioritize, recover | Outbox, ACKs, loss |
| Controller crash | Stop only the test Head process | Election with quorum; ongoing local work | Epochs, timeline, worker FPS |
| No quorum | Isolate voting members in test cluster | Pause global coordination safely | Rejected writes, degraded indicator |
| Worker disconnection | Interrupt cluster communication, not local camera process | Local inference, outbox, reconciliation | Local logs, replay records |
| Worker process crash | Stop worker test process | Reassign accessible sources/tasks | Task ownership and unavailable camera status |
| Workload burst | Submit bounded batch of test inference jobs | Scheduling/adaptation/backpressure | Queue and deadline metrics |
| Add laptop | Launch authenticated agent | Discovery and possible rebalancing | Topology, capability and assignments |
| Gracefully remove laptop | Drain and stop test agent | Move eligible work, flush events | Drain and completion logs |
| Restore connectivity | Remove test impairment | Reconnect, replay and deduplicate | Backlog and reconciliation |

### 10.2 Safeguards

All fault injection is opt-in, authenticated, scoped to authorized lab machines and processes, bounded by duration and intensity, and automatically expires. No arbitrary shell commands from the browser. Implement approved scenario handlers with local watchdogs, preflight resource checks, stop controls and cleanup on disconnect/restart. Preserve administration access where possible and prefer application-level fault injection for novice demos. The Reset Experiment operation cancels stress jobs, clears temporary test policies, undoes link impairments and verifies recovery; it does not erase recorded results.

## 11. Benchmark Lab and research evaluation

### 11.1 Execution baselines

| Strategy | Description |
|---|---|
| Centralized | One processing machine receives camera streams and performs inference |
| Independent edge | Each camera executes locally without inter-edge collaboration |
| Static hierarchical | Fixed task placement under a Head; no predictive changes |
| ORBIT-EDGE | Predictive, adaptive, collaborative placement and recovery |

An independent baseline may lack global association altogether; report cross-camera metrics as unavailable unless a comparable association method is explicitly added. A fair comparison should distinguish common analytics capability from architecture-specific features.

### 11.2 Experiments

| Experiment | Independent variable | What to measure |
|---|---|---|
| Normal steady operation | Architecture mode | Latency, FPS, resource use, bytes |
| Gradual overload | Arrival rate / CPU contention | Prediction lead time, queue, latency and missed deadlines |
| Burst workload | Concurrent jobs | Throughput, backpressure, drops |
| Heterogeneous hardware | CPU vs GPU placement | Model latency, capacity and scheduling benefit |
| Network degradation | RTT, bandwidth, loss | Offload cost, local adaptation, backlog |
| Camera handover | Path, movement pattern, overlap | IDF1, switches, association accuracy, missed arrivals |
| Adaptive profile | FPS / resolution / model | Accuracy-quality-cost trade-off |
| Head failure | Stop active controller | Detection/election/restoration times, continuity |
| Worker failure | Stop/partition worker | Recovery availability, migration overhead |
| Offline recovery | Disconnection duration | Buffer depth, replay delay, duplicates |
| Scale-out | Number of physical workers | Aggregate throughput, P95 latency, control overhead |
| Viewer scaling | Number of browser sessions | API latency, CPU, bandwidth, WebSocket lag |

### 11.3 Metrics and definitions

- End-to-end latency: capture/submit timestamp to usable result; P50, P95 (and P99 if enough observations). Avoid subtracting unsynchronized timestamps without clock-offset handling; record same-machine round-trip measurements when suitable.
- Throughput: successfully completed tasks or valid processed frames per second.
- Capture, processed and preview FPS measured separately.
- Communication overhead: actual data/control/preview bytes per interval, preferably report categories separately.
- Resource utilization: sampled CPU, RAM, GPU and queue statistics per device with hardware context.
- Deadline miss rate: missed eligible deadlines divided by eligible scheduled tasks; also report rejected and dropped work.
- Tracking quality: IDF1, ID switches, association precision/recall on labeled sequences; detection quality where labeled data exists.
- Migration overhead: setup time, checkpoint/transfer bytes, service interruption and time to stable performance.
- Leader recovery time: measured failure onset to confirmed new Head capable of coordination, with detection and election phases distinguished.
- Inference continuity: fraction of eligible streams continuing valid local work during disruptions.
- Sync delay: reconnect to durable acknowledgement of buffered records.
- Prediction error: MAE/RMSE of forecasts and detection lead time/false alarms.
- Optional energy measurement: compare battery/power only with supported instrumentation; utilization is not an energy measurement.

### 11.4 Methodology

1. Use the same input streams, run duration, workload arrival schedule and fixed model requirements for comparable modes.
2. Fix or explicitly report hardware, model versions, network conditions, software versions and scheduler parameters.
3. Standardize warm-up and distinguish cold model-loading from steady-state behavior.
4. Repeat runs (start with at least three per scenario; increase if possible), vary run order and report observed variance and failures.
5. Use prerecorded or consented controlled video with manually labeled local/cross-camera IDs for quality measurements.
6. Test scaling on physical devices; label single-machine simulation separately.
7. Include camera/dashboard preview traffic consistently or separately report it in all modes.
8. Report accuracy/latency trade-offs; do not treat fewer analyzed frames as an unqualified latency gain.
9. Export raw metrics, run manifests and plotting data; document reproducible commands after implementation.
10. Never fabricate benchmark values. If an experiment cannot complete, report its limitation.

**Ablation study:** disable prediction (reactive), context-aware handover, adaptive inference, collaborative offloading and failure recovery separately when safe and meaningful; compare the effect of each feature. Compare with static scheduling and consider control/communication overhead. Present results even when ORBIT-EDGE underperforms.

## 12. Communication and data design

### 12.1 Protocols

| Channel | Proposed protocol | Information |
|---|---|---|
| Discovery | mDNS/Zeroconf plus explicit bootstrap fallback | Cluster service and endpoint |
| Agent ↔ controller | gRPC (or HTTP initially) with authentication and encrypted transport | Enrollment, heartbeat, telemetry, commands, acknowledgments |
| Worker ↔ worker | Authenticated gRPC messages/streams | Handover metadata, bounded task inputs and outputs |
| Browser ↔ controller | HTTPS REST + WebSocket | Commands, snapshots, real-time events |
| Video preview | On-demand low-rate JPEG stream or WebRTC extension | Authorized annotated preview |
| Consensus/storage | etcd client API over secured connections | Leadership lease and authoritative control state |

Use versioned message schemas, correlation IDs, timeouts, bounded retries, message-size limits and backpressure. mDNS may fail across Wi-Fi client isolation, VLANs or inconsistent firewall settings; support explicit bootstrap IP/hostname.

### 12.2 Example data contracts (proposed)

```json
{
  "node_id": "orbit-w02",
  "session_id": "agent-session-19",
  "sequence": 402,
  "sampled_at": "2026-01-01T10:00:00Z",
  "cpu_pct": 78.4,
  "ram_available_mb": 4096,
  "gpu_pct": null,
  "rtt_ms": 12,
  "queue_depth": 8,
  "processed_fps": 12.5,
  "health": "active"
}
```

```json
{
  "task_id": "task-001",
  "type": "object_detection",
  "source_camera": "camera-a",
  "owner_node": "orbit-w01",
  "execution_node": "orbit-w02",
  "priority": "high",
  "deadline_ms": 300,
  "required_model": "detector-v1",
  "frame_sequence": 192,
  "assignment_epoch": 7,
  "state": "running"
}
```

```json
{
  "event_id": "worker-01:session-20:track-event-42",
  "event_type": "handover_candidate",
  "source_camera": "camera-a",
  "local_track_id": "camera-a:session-20:12",
  "global_track_id": "track-007",
  "object_class": "test_object",
  "captured_at": "2026-01-01T10:00:05Z",
  "candidate_camera": "camera-b",
  "appearance_descriptor_ref": "descriptor-42",
  "estimated_arrival_ms": 3000,
  "prediction_confidence": 0.72
}
```

Example timestamps and values are placeholders. Appearance descriptors can be compact numeric vectors where supported and authorized; do not expose them in ordinary UI logs. Task state can be queued, reserved, running, migrating, completed, failed, canceled or expired. Lifecycle transitions should be validated.

### 12.3 Proposed management API

| Endpoint | Purpose |
|---|---|
| GET /api/v1/cluster | Snapshot, active Head and quorum |
| GET /api/v1/nodes | Node inventory and state |
| GET /api/v1/nodes/{id}/metrics | Historical telemetry |
| POST /api/v1/nodes/{id}/drain | Authorized graceful removal |
| GET /api/v1/cameras | Camera sources and processing status |
| PATCH /api/v1/cameras/{id}/profile | Update approved inference profile |
| GET /api/v1/tracks/{id}/journey | Track history and confidence |
| GET /api/v1/tasks | Workload inventory |
| POST /api/v1/tasks | Submit authorized task |
| POST /api/v1/tasks/{id}/reassign | Request validated reassignment |
| GET /api/v1/decisions | Explainable scheduling records |
| GET /api/v1/incidents | Failure/recovery events |
| POST /api/v1/experiments/chaos | Start bounded authorized scenario |
| POST /api/v1/experiments/{id}/stop | Cancel/restore experiment |
| POST /api/v1/benchmarks | Initiate benchmark run |
| GET /api/v1/benchmarks/{id} | Run status/results |
| GET /api/v1/events | Filter event history |
| PATCH /api/v1/policies | Validate and commit policy changes |
| WS /api/v1/live | Snapshot/delta event stream |

All mutations return a request/operation ID and authorization result; asynchronous progress comes from events. This is a proposed API, not an implemented contract.

### 12.4 State/storage ownership

| Data | Storage | Notes |
|---|---|---|
| Leadership lease/epoch | etcd | Authoritative replicated coordination |
| Assignments and policies | etcd | Atomic state transitions and fencing |
| Worker identities/capability registry | etcd plus local cache | Durable membership with separate freshness |
| Worker tracking outbox/checkpoints | Local SQLite | Durable retry, retention and idempotency |
| Telemetry history / benchmark data | SQLite or PostgreSQL for aggregated history; optionally Prometheus | Do not overload consensus log |
| Tracking lifecycle/events | Local durable store + aggregate event store | Versioned ID aliases and deduplication |
| Models | Local model cache | Explicit version and checksum |
| Preview frames | Bounded transient memory | No permanent raw video by default |
| Audit and decisions | Durable structured logs | Correlation and restricted access |

Define consistent schemas, indexes on event ID/node ID/timestamp, retention policies and backups for records needed by the experiment. A local historical store on the Head is not automatically replicated; explicitly document availability limitations or replicate/export it if required.

## 13. Security and privacy

- Enroll only authorized agents; discovery is not authentication. Use administrator-issued scoped tokens or device credentials with revocation and rotation.
- Authenticate browser users; roles: viewer (read only), operator (approved task/settings actions), administrator (enrollment, policies and bounded chaos tests).
- Protect agent and browser communication with TLS; prefer mutual authentication for workers and restricted access to etcd. Do not expose the cluster publicly by default.
- Validate every message, task size, device ID, assignment epoch, permission and deadline; enforce resource bounds and replay/idempotency rules.
- Store secrets outside version control; provide an example environment file without real secrets.
- Limit permitted model/source types; never expose arbitrary command execution from the dashboard.
- Log administrative actions and scheduling decisions; protect log access and avoid embedding secrets/appearance vectors.
- Consent to capture team members or use marked toys/prerecorded fixtures. Avoid facial recognition and identity claims.
- Store only the compact metadata needed for the experiment. Use restricted preview access, short retention and an explicit policy for optional selected image crops.
- Define test-network boundaries, backup and cleanup procedures. If the local network is not trusted or allows no peer connections, use an approved isolated lab network.
- Security scope is a controlled prototype; perform permission, enrollment, stale-command and input validation tests before demonstration.

## 14. Technology stack

These are recommended candidates, not mandatory version claims. Verify supported Python, hardware, model licensing and dependency compatibility when pinning versions.

| Component | Proposed technology | Why |
|---|---|---|
| Frontend | React, TypeScript, Vite | Familiar, modular command center |
| Design system | Tailwind CSS, shadcn/ui | Accessible dashboard components |
| Topology | React Flow | Dynamic interactive graph |
| Charts | Recharts | Live telemetry and comparative charts |
| Motion | Motion (optional) | Restrained task/link transitions |
| UI state | Zustand or React state | Shared cluster state |
| API/control | Python, FastAPI, Pydantic | Async APIs, clear schemas |
| Live UI | WebSockets | Push actual events |
| Agent/peer RPC | gRPC / Protocol Buffers | Typed worker/task messages |
| Node discovery | Zeroconf/mDNS | LAN service discovery with configured fallback |
| Capture | OpenCV | Webcam / stream / video adapter |
| Detection | Lightweight YOLO-family detector | Real-time object detection |
| Tracking | ByteTrack | Local multi-object association |
| Cross-camera matching | Appearance descriptors, timestamps, topology | Context-aware global association |
| Resource metrics | psutil, optional NVML | Platform-aware hardware statistics |
| Prediction | NumPy + EWMA / regression | Lightweight interpretable forecasts |
| Scheduling | Custom Python algorithm | Research contribution |
| Consensus | etcd / Raft | Replicated state and quorum-backed election |
| Local persistence | SQLite | Outbox and checkpoints |
| History | SQLite or PostgreSQL; optional Prometheus | Time-series and experiment records |
| Packaging | Docker / Docker Compose | Reproducible control services |
| Runtime testing | Python pytest, frontend tests, end-to-end browser tests | Component and workflow verification |
| Fault injection | Bounded application-level test adapter; Linux tc netem where approved | Reproducible network impairments |
| Authentication | Agent credentials, TLS, browser sessions or scoped JWT | Controlled access |

On Windows, laptop webcam and GPU access may be easier via a native Python agent; run consensus/control-plane dependencies in containers where suitable. Linux agents may use explicit devices. Do not assume Docker Desktop directly supports all hardware pass-through. Start with native capture and a controlled deployment, then containerize compatible services.

## 15. Repository structure

Proposed monorepo layout:

```text
ORBIT-EDGE/
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── docs/
│   ├── architecture.md
│   ├── deployment.md
│   ├── protocols.md
│   ├── algorithms.md
│   ├── demo-guide.md
│   └── evaluation.md
├── controller/
│   ├── app/
│   │   ├── api/
│   │   ├── cluster/
│   │   ├── telemetry/
│   │   ├── forecasting/
│   │   ├── scheduler/
│   │   ├── migration/
│   │   ├── association/
│   │   ├── consensus/
│   │   ├── events/
│   │   ├── security/
│   │   └── main.py
│   └── tests/
├── worker/
│   ├── agent/
│   │   ├── discovery/
│   │   ├── monitoring/
│   │   ├── capture/
│   │   ├── inference/
│   │   ├── tracking/
│   │   ├── peer/
│   │   ├── executor/
│   │   ├── synchronization/
│   │   ├── fault_injection/
│   │   └── main.py
│   └── tests/
├── shared/
│   ├── schemas/
│   ├── proto/
│   └── configuration/
├── dashboard/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── topology/
│   │   ├── charts/
│   │   ├── api/
│   │   ├── hooks/
│   │   ├── stores/
│   │   └── types/
│   └── tests/
├── experiments/
│   ├── scenarios/
│   ├── baselines/
│   ├── fixtures/
│   ├── metrics/
│   ├── results/
│   └── analysis/
├── deployment/
│   ├── local/
│   ├── cluster/
│   └── consensus/
├── scripts/
└── tests/
    ├── integration/
    ├── end_to_end/
    └── failure_recovery/
```

Model binaries, private footage, databases, credentials and bulky generated benchmark artifacts should not be committed indiscriminately. Track checksums/configuration and provide download/install or controlled storage instructions appropriate to applicable licenses.

## 16. Deployment plan

### 16.1 Prerequisites

- Ideally 3–5 physical laptops, preferably with diverse compute capabilities.
- Authorized local Wi-Fi/Ethernet network allowing peer communication.
- Webcams, independent IP/phone streams or consented prerecorded test videos.
- Compatible Python runtime, Node.js toolchain, Git and Docker for services where appropriate.
- Common model weights/runtime available locally, with versions verified and hardware benchmarked.
- Time synchronization for timestamp-based analytics, or explicit offset estimation.
- Secure enrollment credentials and reachable bootstrap endpoints.

### 16.2 Planned deployment sequence

1. Establish approved network connectivity and check actual peer access/firewall policy.
2. Configure each physical node's identity and dependencies.
3. Start three consensus voters on separate machines for failover experiments.
4. Start eligible Head candidates and elect the application controller.
5. Start worker agents; enroll, benchmark and verify heartbeats.
6. Configure available camera sources and inference profiles.
7. Start dashboard; verify authenticated snapshot and real-time stream.
8. Run baseline detection and peer task smoke tests.
9. Verify controlled fault handlers and cleanup before any demonstration.
10. Record configuration manifest and begin reproducible benchmarks.

Develop a local mock/single-host mode for UI and unit/integration tests, visibly marked simulation. Actual commands and install scripts will be documented when the implementation exists. This proposal intentionally does not pretend that cloning this README alone produces a runnable platform.

## 17. Implementation roadmap

| Phase | Deliverables | Exit criteria |
|---|---|---|
| 0 — Planning | Repository, message schema, architecture, hardware survey | Team agrees on scope and interfaces |
| 1 — Cluster backbone (P0) | Registration, discovery, heartbeats, telemetry, live snapshot/UI | New real workers join without restart |
| 2 — Local analytics (P0) | Capture, detector, tracker, previews and local events | Each worker independently processes a stream |
| 3 — Collaboration (P1) | Peer links, global IDs, handover hints, journey UI | Test object transfers between camera zones |
| 4 — Orchestration (P1) | Forecast, static/reactive/predictive scheduler, adaptive profiles, edge rescue | Real offload and decision traces |
| 5 — Reliability (P2) | Durable outbox, reconciliation, replicated assignments, election, fencing | Disconnect and controller failure tests pass |
| 6 — Command center and Chaos Lab (P3) | All essential screens, controls, recovery and migration timelines | Live demonstrable actions with cleanup |
| 7 — Evaluation (P3) | Baselines, run manifests, actual charts, ablations and scaling tests | Reproducible results and measured trade-offs |
| 8 — Optional polish (P4) | Collaborative verification extensions, energy optimization, 3D twin/what-if | Added only after core works reliably |

Build a thin end-to-end vertical slice first: one registered worker, one camera, one actual telemetry graph, one task event. Extend to real multi-node coordination before polishing screens. Suggested duration is a semester; schedule and difficulty depend on hardware, team size and course deadline. Reliability phase needs early design, even if full failover demos come later.

## 18. Testing and acceptance criteria

| Area | Required tests |
|---|---|
| Registration | Valid/invalid enrollment, duplicate node ID, reconnect, new laptop, graceful drain |
| Monitoring | Real load reflected, missing sensor, out-of-order/stale samples, bounded history |
| Scheduling | Hard constraints, normalized scores, reservation race, deadlines, cooldown, no feasible node |
| Inference | Multiple source adapters, CPU fallback, profile switch, bounded queue, frame sequence correctness |
| Multi-camera | Correct/incorrect matches, ambiguous IDs, expired handover, clock differences, disconnected peer |
| Offload/migration | Successful transfer, timeout/retry, stale result rejection, inaccessible camera, rollback, duplicate task |
| Offline | Buffer persistence across restart, retry, duplicate event, partial replay, retention exhaustion |
| Consensus | Single Head, stale lease/epoch rejection, Head crash, no quorum, old Head return |
| Dashboard | Dynamic nodes, role change, multi-user access, reconnect/delta gap, loading/errors, unavailable metrics |
| Security | Unauthorized worker/action, invalid payload, permissions, expired credential, restricted logs |
| Chaos | Target bounds, cancellation, watchdog expiry, rollback and cleanup |
| Benchmark | Consistent run setup, metric correctness, exports, repeats, no fake results |

Acceptance gates:
- Demonstrate at least three physical devices if available; report exact topology.
- Register and remove a worker at runtime, with live UI changes.
- Process video locally on multiple nodes and exchange real metadata.
- Show a real eligible task offloaded to a peer and a traceable scheduling decision.
- Demonstrate adaptive inference in response to resource/activity changes.
- Show cross-camera matching with measured outcomes, including uncertainties.
- Demonstrate local work during disconnection and durable replay after reconnection.
- Demonstrate safe Head replacement when quorum remains and safe degraded mode without quorum.
- Verify dashboard reflects actual events and can reconnect after failure.
- Record at least the four baseline strategies or explicitly document any unavailable baseline; present actual evaluation rather than predetermined improvements.

## 19. Live demonstration

### 19.1 Physical arrangement

Use laptop cameras or independent streams for three adjacent zones; one extra available laptop can join later. Put the command center on a projector or large screen. Use a marked toy object or consenting participant to make cross-camera movement reproducible. Prepare prerecorded fallback clips if live lighting, camera access or Wi-Fi causes issues. A fallback video must be labeled and still processed by the system, not confused with a live camera.

### 19.2 Demonstration sequence

| Act | Presenter action | What the audience sees |
|---|---|---|
| 1 — Cluster comes alive | Start agents and open overview | Nodes appear, Head role, real CPU/GPU/RAM and cameras |
| 2 — Collaborative intelligence | Move marked object A → B → C | Local/global IDs, handover hint, next camera preparation, object journey |
| 3 — Edge rescue | Inject bounded CPU pressure on one worker | Actual resource trend, forecast, decision explanation, peer task traffic, quality adaptation |
| 4 — Dynamic expansion | Start an additional laptop | Automatic registration, capacity change, topology expands, eligible allocation |
| 5 — Connectivity loss | Disconnect worker's cluster link, preserve local camera | Stale UI status, local processing logs, outbox growth |
| 6 — Reconciliation | Restore link | Pending event replay, deduplication, identity reconciliation and backlog reduction |
| 7 — Head failure | Stop current test Head | Heartbeat timeout, quorum election, new Head, dashboard reconnection |
| 8 — Recovery | Restart former Head or restore test cluster | Safe role rejoin, authoritative state continuity |
| 9 — Quantitative evidence | Open Benchmark Lab | Actual comparisons, metrics, scaling curve and observed trade-offs |

For each act, explain the edge concept, trigger, actual system behavior and measured outcome. A suggested 10–15 minute demo is illustrative; shorten or pre-run long benchmark scenarios as needed. Keep a known-good deployment manifest and record proof of successful real runs before presentation.

### 19.3 Demo narration

“ORBIT-EDGE converts ordinary heterogeneous laptops into a self-organizing local edge cluster. Video is processed near its source, while workers collaborate using compact events and selected tasks. Our controller predicts resource strain instead of merely reacting to it. The dashboard makes every decision visible. We can add a laptop, relieve an overloaded device, interrupt connectivity, and replace a failed controller. Finally, our experiments quantify the benefits and costs compared with centralized and static alternatives.”

Do not describe an incomplete feature as working. Show screenshots or simulation only as labeled future design if hardware tests are unavailable.

## 20. Team allocation

Suggested split for a four-member team; adjust for actual team size and skills.

| Member | Primary ownership | Interfaces |
|---|---|---|
| 1 — Infrastructure/control | Discovery, registration, telemetry, consensus, authoritative state | Worker agent, scheduler, live API |
| 2 — Resource intelligence | Forecast, scheduler, adaptive policies, offloading/migration | Capability schema, executors, decision log |
| 3 — Collaborative analytics | Capture, detection, local tracking, global association, handover, offline event format | Worker runtime, peers, journey API |
| 4 — Command center/evaluation | React UI, topology, charts, Chaos Lab controls, benchmark tooling | Controller API/events, metrics, scenario handlers |

All members contribute integration tests, physical deployment and benchmark runs. Agree on shared schemas before independent feature branches. Use pull requests, review, small commits, shared mocks/fixtures and CI. Avoid coupling UI implementation directly to a fixed number of devices or hardcoded fake results.

## 21. Risks, limitations and trade-offs

| Risk | Mitigation / honest limitation |
|---|---|
| Weak laptops / no GPU | Lightweight model, lower resolution, profile devices and CPU fallback |
| Windows camera/GPU access | Native agent where needed; validate actual hardware |
| LAN discovery blocked | Configured bootstrap endpoint; approved network |
| Offload overhead > local benefit | Estimate transfer/queue cost, cap requests, compare measured results |
| Stale frame results | Sequence IDs, timeouts, bounded queues and validation |
| Incorrect cross-camera association | Controlled markers, time/topology gating, confidence and manual labels |
| Camera source disappears with failed laptop | Independent stream for recoverable source; mark built-in camera unavailable |
| Tracker state cannot be fully serialized | Application-level summaries/checkpoint; measure ID discontinuity |
| Head fails without voting majority | Local operation continues but global changes pause |
| Split brain | Quorum-backed application leadership, fencing and atomic state transitions |
| Clock drift | Offset estimates, bounded match windows, timestamp uncertainty |
| Queue or outbox grows indefinitely | Resource bounds, backpressure, retention, alerting |
| Stale UI / dashboard failure | Real timestamps, reconnect, snapshot resync; dashboard separate from execution |
| More viewers use more bandwidth | Shared aggregation, throttled previews, subscription limits |
| Higher node count increases coordination overhead | Measure control traffic, avoid broad peer broadcasting |
| Predictive false alarms / thrashing | Calibrate forecast, tune hysteresis, expiry and minimum benefit |
| Accuracy loss from reduced inference | Minimum profiles and quality-aware evaluation |
| Thermal/battery data unavailable | Display N/A; no invented readings or universal limits |
| Privacy and retention | Consent, scoped previews, transient identifiers and restricted metadata |
| Excessive scope | Prioritize real cluster + signature mechanisms before optional polish |

Research novelty is not established by combining existing components. A focused literature review should compare context-aware scheduling, multi-camera edge collaboration, adaptive inference and fault-tolerant orchestration. The proposed contribution is the integration and experimentally evaluated scheduling strategy, especially the link between physical camera events and proactive compute placement.

## 22. Expected outcomes and academic relevance

### 22.1 Deliverables

- Working dynamic Head-Worker cluster with real laptop agents.
- Live hardware/network monitoring and capacity inventory.
- Predictive, interpretable resource scheduling engine.
- Adaptive inference and real collaborative task offloading.
- Multi-camera local tracking, global association and predictive handover.
- Offline buffering and synchronization with explicit data consistency semantics.
- Quorum-backed Head failover and safe degraded execution.
- Professional real-time Command Center with dynamic topology, resource views, camera/track journeys, workload/migration timeline, recovery center, Chaos Lab, Benchmark Lab, logs and settings.
- Reproducible comparison of centralized, independent, static and ORBIT approaches, with raw metrics, graphs and trade-offs.
- Source code, deployment documentation, experiment manifest, tests, presentation and demo script.

### 22.2 Relation to edge computing coursework

| Concept | ORBIT-EDGE implementation |
|---|---|
| Local edge computation | Detection/tracking near cameras |
| Centralized/hierarchical architecture | Logical Head and shared management plane |
| Decentralized/hybrid architecture | Local workers and inter-edge communication |
| Resource discovery | Authenticated dynamic registration |
| Heterogeneity | Capability profiles and execution benchmarks |
| Resource management | Monitoring, forecasts, placement and constraints |
| Load balancing / offloading | Edge rescue and bounded peer tasks |
| Service deployment / migration | Portable runtimes, reassignment and checkpoints |
| QoS | Deadline/priority-aware execution and quality adaptation |
| Intermittent connectivity | Local inference, outbox and replay |
| Fault tolerance | Replicated control state, elections, fencing |
| Scalability | Runtime membership and workload/user scaling tests |
| Edge data management | Compact metadata and on-demand previews |
| Digital twin | Synchronized topology, telemetry and state model |
| Edge-as-a-Service concepts | Internal typed workload submission/placement interface; public general-purpose EaaS is not required |

This proposal aligns conceptually with the course topics of edge architecture and resource management. Formal paper comparisons and citations should be added during a dedicated literature review; this design document is not claiming to reproduce a specific reference architecture or conform to a complete ETSI MEC standard.

## 23. Definition of done

- [ ] Dynamic registration, capacity discovery and live topology function with physical laptops.
- [ ] Worker execution is independent of the browser and cloud.
- [ ] Actual metrics and inference outputs are visible; stale/simulated data are clearly labeled.
- [ ] Scheduler has documented candidate constraints, explainable scores, forecasting and adaptive actions.
- [ ] Real peer offloading/reassignment works; inaccessible data sources are handled honestly.
- [ ] Camera handover and identity association are demonstrable, with confidence and measured quality.
- [ ] Disconnected workers preserve permitted local progress and replay durable records.
- [ ] Head failover works with quorum; stale commands and no-majority mutations are blocked.
- [ ] Dashboard supports changing node, camera and viewer counts without hardcoded membership.
- [ ] Chaos tests are bounded, authorized and reversible; reset verifies cleanup.
- [ ] Benchmark Lab reports reproducible observed results rather than illustrative numbers.
- [ ] Unit, integration, security, recovery and relevant browser tests pass.
- [ ] Dependencies, installation, environment, repository and actual demo workflow are documented.
- [ ] Team can explain the edge computing problem, architecture, algorithm, limitations and experimental results.

---

**Final vision:** ORBIT-EDGE is an intelligent, scalable, collaborative and self-healing edge computing platform. Its multi-camera application makes the behavior of edge computation tangible, while its Command Center makes the infrastructure, resource decisions, task movement, scalability and recovery observable and controllable. The project succeeds when these mechanisms operate on actual devices and their advantages and costs can be measured—not merely when an attractive dashboard is displayed.
