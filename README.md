# ORBIT-EDGE X

**Self-organizing edge computing for collaborative camera analytics and resilient workload orchestration.**

ORBIT-EDGE X turns ordinary heterogeneous laptops into a LAN-connected edge cluster. A logical Head coordinates resources and assignments. Workers process video near each camera, exchange compact events, and can share eligible work when local capacity is exhausted. The research evaluates whether predictive placement using resource pressure and camera context improves service continuity, latency and bandwidth relative to simpler approaches.

> **Stage — Review 1 foundation.** The repository contains a runnable synthetic-frame/HTTP prototype, Vignesh's standalone resource monitoring and scoring module, development contracts and the team workflow. Real camera AI, multi-node scheduling, dashboard and quorum recovery are planned implementation cores.

## Start in five minutes

Requires Git and Python 3.11–3.13. The starter uses only the standard library.

```sh
git clone https://github.com/ysujith728/orbit-edge-x.git
cd orbit-edge-x
python -m unittest discover -s tests -v
python -m orbit_edge demo
```

The demo starts a loopback Head, generates image pixels at a worker, runs a simple threshold detector and posts actual detection events. It prints an observed local processing/HTTP round-trip summary. Synthetic data and single-host execution are explicitly labeled.

Run the standalone resource sampler and full suite with the pinned project dependencies:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m src.resource_management.resource_monitor --node-id laptop-a --cpu-interval 0.25
```

The sampler reports real host resource measurements and a weighted headroom score. See [Vignesh's Module 1.3 evidence](docs/progress/module-1/vignesh.md).

To exercise real network transport between two machines on an authorized LAN:

```sh
# Head laptop (replace the bind address with its local LAN IP)
python -m orbit_edge head --host 192.168.1.10 --port 8765 --token review-local
# Worker laptop (replace the URL with the same Head IP)
python -m orbit_edge worker --head http://192.168.1.10:8765 --node laptop-b --token review-local --frames 20
```

Use your actual IP and a shared private session token. The starter HTTP endpoint is for an isolated trusted test LAN. Inspect `/health` or the authenticated `/snapshot` endpoint. Never expose it publicly.

## Target architecture

```mermaid
flowchart LR
  C1[Camera A] --> W1[Worker A]
  C2[Camera B] --> W2[Worker B]
  C3[Camera C] --> W3[Worker C]
  W1 <-->|Telemetry and commands| H[Active Head]
  W2 <-->|Telemetry and commands| H
  W3 <-->|Telemetry and commands| H
  W1 <-->|Metadata and eligible tasks| W2
  H <-->|Quorum state| Q[Three control voters]
  H --> D[Command Center]
```

The target integrates nine capabilities: cluster management, resource monitoring, intelligent scheduling, adaptive inference, cross-camera identity, predictive handover, task offloading, fault-tolerant leadership, and offline synchronization. The dashboard, Chaos Lab and Benchmark Lab make those capabilities observable. LF Edge NanoMQ is a planned alternative metadata transport.

## Team and ownership

| Member | Primary implementation | Additional ownership |
|---|---|---|
| Sujith (M1) | Distributed node management | Dashboard, camera handover coordination |
| Bhavith (M2) | Edge AI and video analytics | Local inference, tracking, identity matching |
| Vignesh (M3) | Resource management and scheduling | Monitoring, quality policy, benchmark analysis |
| Harshith (M4) | Communication, deployment and fault tolerance | Offload transport, durable outbox, quorum recovery |

All members participate in literature, architecture, experiments and documentation.

## Work on a core

1. Read [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).
2. Fetch the [documentation branch](https://github.com/ysujith728/orbit-edge-x/tree/documentation). Its implementation plan assigns dates, owners, PR reviewers and integration dependencies.
3. On main, create `feature/core-XX-short-name`, implement only its module against the shared contract or fixture, and open a PR with its acceptance evidence.
4. Integration cores join independently tested modules. Create a separate PR once their prerequisites pass.

## Repository map

| Path | Purpose |
|---|---|
| `orbit_edge/` | Shared contract and Review 1 executable starter |
| `src/resource_management/`, `shared/` | Existing resource sampler, scoring and typed task/telemetry contracts |
| `tests/` | Contract and prototype checks |
| `prototype/` | Review 1 run guide and evidence instructions |
| `.claude/skills/` | Reusable core, integration and evidence workflows |
| `.github/` | CI, issues and pull request template |
| [documentation](https://github.com/ysujith728/orbit-edge-x/tree/documentation) | Architecture, SORs, per-core specifications, literature, evaluation, project schedule and Review 1 materials |

Review 1 is tentatively **6–7 January 2027**. The team’s immediate goal is a repeatable data generation → edge processing → network event → Head demonstration, supported by the instructor’s nine required report sections.

## Research principles

Local video processing, bounded queues, typed messages, explicit uncertainty, consented footage, reproducible comparisons and real observations. The eventual cluster is designed to continue permitted local processing during a Head outage.
