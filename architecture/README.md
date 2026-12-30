# Architecture

**In short:** phones send video to nearby laptops. Laptops analyse it and send small text records to one coordinator, the Head. The dashboard reads from the Head. See the [project guide](../docs/GUIDE.md) for a full example.

## What runs for Review 1

```mermaid
flowchart LR
    P1[Phone 1] -->|video C13| WA
    P2[Phone 2] -->|video C13| WB
    subgraph WA[Laptop A worker]
        DA[Detect C02] --> TA[Track C06] --> OA[Outbox C08]
        TA --> SA[Search records C15]
    end
    subgraph WB[Laptop B worker]
        DB[Detect C02] --> TB[Track C06] --> OB[Outbox C08]
        TB --> SB[Search records C15]
    end
    subgraph HEAD[Head]
        R[Members C01] --> S[Scheduler C07] --> W[What-if C16]
        HO[Next camera C05] --> M[Missing arrival C14]
        HO --> S
        HO --> WK[Wake next camera C17]
        M --> LOG[Alert log and score C18]
    end
    WK -.->|wake up| WB
    OA -->|text records| HEAD
    OB -->|text records| HEAD
    HEAD --> UI[Control room C09]
```

The Head is fixed for Review 1. The diagrams below show the full target design, including the parts planned later: election (C12), matching people across cameras (C10) and peer execution of camera work (INT-04).

## Architecture decision

| Candidate | Strong point | Limitation for this workload |
|---|---|---|
| Central server | Simple management and combined camera context | Raw video traffic, single bottleneck and failure point |
| Independent edge | Local privacy and low response delay | No collaboration or dynamic resource sharing |
| Static hierarchy | Global inventory and deterministic placement | Slow response to pressure/partition, fixed controller |
| Peer-only mesh | Local autonomy | Coordination and ordering complexity as nodes grow |
| LF Edge platforms (`EVE-OS` / `EdgeX` / `Open Horizon`) | Production zero-trust OS (`EVE-OS`), ONVIF video microservices (`EdgeX`), autonomous fleet rollout (`Open Horizon`) | Bare-metal OS flashing (`EVE-OS`) or full microservice stacks (`EdgeX`) add setup overhead on mixed Windows/Linux team laptops without built-in predictive cross-camera scheduling |
| **Hybrid hierarchical edge (+ LF Edge NanoMQ)** | Local inference plus logical Head, directed peer collaboration, replicated control, and lightweight **NanoMQ** event transport | More protocol and recovery complexity |

**Why hybrid suits this problem.** Video must be processed near the phone (as with independent laptops), but someone leaving camera 1 can only be missed at camera 2 if something sees both (as with a central server). The hybrid design gives both.

**What we changed from a standard hierarchy:** records are kept locally when the Head is away, searches are sent to the laptops, the scheduler uses predicted arrivals, and a broken camera is never reported as a missing person.

Use the hybrid design, adapting autonomous offline survivability from **EVE-OS**, local video-analytics ingestion from **EdgeX** deployment studies, and **NanoMQ** as the bounded MQTT adapter (`CORE-04`). Keep the worker data plane independent from the Head. Centralize scheduling decisions under a leased leader with persisted assignment epochs. Let selected workers communicate directly for eligible tasks and metadata. Consensus voters are separate logical roles from ordinary worker membership.

## L0 — Context

```mermaid
flowchart LR
    Cam[Camera sources] --> Edge[ORBIT-EDGE X LAN cluster]
    Operator[Team operator] <-->|HTTPS/API and events| Edge
    Edge --> Evidence[Local benchmark artifacts]
    Edge -. optional .-> Broker[LF Edge NanoMQ]
```

## L1 — Components

```mermaid
flowchart TB
    subgraph Control["Logical Head"]
        Registry[Registry C01]
        Scheduler[Forecast/scheduler C07]
        Handover[Handover C05]
        Association[Global identity C10]
        API[Read API and events C09]
        Registry --> Scheduler
        Handover --> Scheduler
        Association --> Handover
    end
    subgraph Worker["Worker agent"]
        Capture[Capture + detector C02] --> Track[Tracking C06]
        Track --> Box[Durable outbox C08]
        Mon[Telemetry C03] --> Local[Adaptive policy C11]
        Local --> Capture
        Peer[Peer executor C04] --> Capture
    end
    Box --> Association
    Mon --> Registry
    Scheduler --> Local
    Scheduler --> Peer
    Quorum[(Three voters C12)] <-->|Lease/assignment state| Scheduler
    API --> UI[Command Center C09]
    Peer <-->|Selected frame/crop + result| Other[Other workers]
```

## L2 — Main processing flows

```mermaid
sequenceDiagram
    participant C as Camera
    participant W as Local worker
    participant H as Head
    participant P as Peer
    C->>W: Frame
    W->>W: Inference and local track
    W->>H: Track event + telemetry
    H->>H: Candidate hint + resource forecast
    H->>W: Policy/assignment with epoch
    W->>P: Eligible bounded task (if beneficial)
    P-->>W: Correlated result
    W->>H: Outcome and timing
```

- Frames remain on their source by default. A dashboard preview or peer offload is explicitly selected, rate-limited and counted in network measurements.
- Head state comprises membership, mappings, task decisions and leader epochs. Worker state comprises local tracks, event outbox and ongoing tasks.
- Use monotonic clocks for local durations, UTC epoch milliseconds for event correlation, report cross-host clock uncertainty.
- On network loss, worker continues local policy and persists events; global mutation requires a valid authoritative lease.
- A disconnected built-in webcam cannot be relocated to another laptop. Independent IP streams and compatible stateless tasks can be reassigned if accessible.

See [contracts](contracts.md), [resource management](resource-management.md) and [deployment](deployment.md).
