# Testbed, deployment and maintenance

## Experimental layout

```mermaid
flowchart LR
    C1[Webcam / clip A] --> A[Laptop A: worker + voter]
    C2[Webcam / clip B] --> B[Laptop B: worker + voter]
    C3[Phone/IP or clip C] --> C[Laptop C: worker + voter]
    A <--> LAN[Approved Wi-Fi or Ethernet]
    B <--> LAN
    C <--> LAN
    LAN <--> D[Laptop D: operator / extra worker]
    LAN <--> H[Logical Head on elected voter]
    H --> DB[(Committed state)]
    D --> Dash[Browser Command Center]
    LAN -. optional .-> MQ[NanoMQ container]
```

Record hardware per laptop (CPU model/cores, RAM, GPU/provider, OS, power mode, camera, IP, software versions). Minimum demo: two physical laptops for Review 1, three independent voters for failover validation; if resources are unavailable, clearly identify logical single-host agents. The Head may colocate with a worker; capacity is counted once. Cloud is optional for future archive only.

## Rollout

| Stage | Action | Evidence |
|---|---|---|
| Review 1 | Native Python starter; 2 hosts, configured IP and token; synthetic fixture + local camera path if ready | CLI outputs, Head snapshot, hardware manifest |
| Phase 2 | Python 3.11/3.12 native agent, OpenCV video capture, ONNX Runtime or lightweight detector, psutil telemetry, HTTP control | camera CPU fallback, capability tests |
| Phase 3 | Containerize Head, browser UI and optional NanoMQ; Docker Compose with pinned tested versions, volumes and healthchecks; native capture when Windows webcam access requires | clean host deploy, restart/persistence |
| Phase 4 | Three Linux/VM voter instances using etcd or equivalent quorum library; separate failure domains for real tests; evaluate k3s only if machines and timeframe permit | Head kill, no-quorum, old leader rejoin |
| Final | Reproducible scripts and benchmark runs; pin versions/model checksums and consented datasets | reproducibility package and demo recording |

Start with native HTTP, isolate test ports to authorized LAN, add TLS and per-agent credentials before longer multi-user testing. Use environment variables or local configuration for tokens. Monitor process health, queue depth, resource samples and last event. Use bounded experiment logs and rotate them. Keep model artifacts and private footage out of Git. Record deployment versions, change log, backup/recovery procedure, and restore test state after experimentation.

## Failure analysis

| Failure | Impact | Mitigation / test |
|---|---|---|
| Capture unavailable | One stream lost | mark unavailable, controlled fallback clip; no invented frames |
| Worker overloaded | Latency, drops | bounded queue, quality policy, eligible offload |
| Congested LAN | delayed metadata, peer task cost | timeout, outbox, local fallback, avoid remote placement |
| Worker crash | in-flight tasks lost | expire assignment, reassign eligible reachable stream, durable records |
| Head crash | coordination interruption | quorum election and epoch fencing, local workers continue |
| No majority | no global mutation | pause allocation, local policy, recover quorum |
| Disk/outbox full | persistence loss | retention cap, alert/drop count, backpressure |
| Clock drift | wrong match or timing | clock offsets, bounded time gates, monotonic local durations |
| Bad camera match | identity switch | confidence and ambiguity threshold, evaluate ID metrics |
| Operator/browser loss | unavailable observability | reconnect snapshot, execution independent |
| Credential leak | unauthorized commands | rotate, scope credentials, avoid public exposure |

Fault experiments target test processes, with explicit duration and cleanup. Use application-level fault adapters first, Linux traffic controls only in a controlled testbed.
