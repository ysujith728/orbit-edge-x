# Testbed, deployment and maintenance

**In short:** develop with plain Python, package the Head and broker with Docker, watch health on the live map, and update one laptop at a time. The [setup guide](../docs/SETUP.md) has every command.

## Experimental layout

**Review 1 testbed.** Phones are the data sources, laptops the edge devices, and one private Wi-Fi network connects them. There is no cloud component.

```mermaid
flowchart LR
    P1[Phone 1<br/>camera] -->|HTTP or RTSP video| A
    P2[Phone 2<br/>camera] -->|HTTP or RTSP video| B
    subgraph NET[Private Wi-Fi or hotspot]
        A[Laptop A<br/>worker, Head :8765<br/>built dashboard on Head]
        B[Laptop B<br/>worker :8766]
        C[Laptop C, optional<br/>spare worker]
        MQ[NanoMQ :1883<br/>transport trial]
    end
    B -->|text records, HTTP| A
    C -.->|text records, HTTP| A
    A -.->|transport trial| MQ
```

**Full target layout,** including election between three laptops:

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

The built dashboard uses the Head's own port. Port 5173 is for Vite development. Keep the operator browser on the Head laptop. Record CPU, memory, GPU provider, power mode, cameras and software per device. Count the Head and its local worker once for capacity. The physical Review 1 test requires two laptops. Automatic election requires three independent voters later. See the [field guide](../review-1/field-guide.md) for test windows and handoffs.

## Development and maintenance plan

| Step | Tool | What we do |
|---|---|---|
| Develop | Python, React, Git branches | One branch per module, tested alone first |
| Test | GitHub Actions | Python 3.11 and 3.13 tests, and dashboard tests, on every pull request |
| Package | Docker | `Dockerfile` for the Head and its dashboard. Runs as a normal user with a health check |
| Deploy | Docker Compose, plain Python | Head and NanoMQ in containers. Workers run directly so they can open cameras |
| Check | `python -m orbit_edge.live check` | Tests packages, tokens, ports, cameras and the Head, and says how to fix problems |
| Monitor | Live map, heartbeats | CPU, memory, queue, FPS, delay and waiting records every 2 s |
| Update | Git tags | Stop one worker, update, restart and check the map before the next |
| Roll back | Previous Git tag or image | Restart the old version. Waiting records stay in the outbox |
| Back up | Copy the `runtime/` folder | It holds each laptop's outbox and search records |

**Why not Kubernetes or k3s now?** k3s suits many identical Linux machines. We have 2 to 4 personal Windows laptops, and workers need direct access to cameras. Compose is enough. We will try k3s only if the Head runs on three Linux machines for election (CORE-12).

**Checked on 30 December 2026:** the Head image builds and reports healthy, and both containers start together, on one Windows computer with Docker 29.5.2.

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

The [Review 1 failure analysis](../review-1/09-failure-analysis.md) explains each case with its test status. This table is the design summary.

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
