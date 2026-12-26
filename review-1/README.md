# Review 1 package | 6–7 January 2027 (tentative)

Use this page as the report index and presentation checklist **exclusively for Review 1**. The instructor rubric lists nine required sections plus LF Edge architecture exploration. Every section below maps directly to the Review 1 scope (`M01`–`M03`), keeping post–Review 1 milestones (`M04`–`M08`) separate on open PRs.

| # | Expected section (Instructor Rubric) | Prepared material | Primary owner | Evidence status / remaining item |
|---|---|---|---|---|
| 1 | Problem description and objectives | [Problem and objectives](01-problem.md), [SOR](../requirements/SOR.md) | Sujith | Prepared; align scope defense across team |
| 2 | Literature survey and research gap | [Research survey](../research/literature.md) | Bhavith | Prepared; each member verifies assigned citations by Dec 27 |
| 3 | Identification of services and performance metrics | [Evaluation protocol](../research/evaluation.md), [SOR](../requirements/SOR.md) | Vignesh | Mapped below across all 3 rubric metric tiers; measurement scripts runnable |
| 4 | Analysis and selection of a suitable edge computing architecture | [Architecture](../architecture/README.md), [LF Edge assessment](../research/lf-edge.md) | Sujith | Includes LF Edge comparison (`EVE-OS`, `EdgeX`, `Open Horizon`, `NanoMQ`) and justification |
| 5 | Initial development, deployment, and maintenance plan | [Deployment](../architecture/deployment.md), [Roadmap](../implementation-plan/roadmap.md) | Harshith | Covers native Python `venv` (Review 1), Docker/Compose (Phase 3), and K3s applicability (Phase 4); complete `hardware-inventory.md` |
| 6 | Preliminary resource management analysis | [Resource management](../architecture/resource-management.md), [real sampler evidence](../docs/progress/module-1/vignesh.md) | Vignesh | `CORE-03` real CPU-load measurements & `CORE-07` scheduler merged; integrated LAN latency pending `INT-01` |
| 7 | Proposed testbed architecture | [Testbed block diagram](../architecture/deployment.md#experimental-layout), [Hardware inventory](hardware-inventory.md) | Sujith | Block diagram ready; fill 4 laptop specs, LAN IPs, and clip/camera sources |
| 8 | Initial prototyping and experimentation | [Demo and evidence](08-prototype.md) | All | Starter, `CORE-01`, `CORE-03`, `CORE-05`, `CORE-07`, and `src/edge_ai/` verified; `INT-01` two-laptop LAN slice due Jan 4 |
| 9 | Preliminary failure analysis | [Deployment failure analysis](../architecture/deployment.md#failure-analysis) | Harshith | Failure matrix ready; demonstrate invalid-token rejection (401), heartbeat expiry (`SUSPECT`/`OFFLINE`), and disconnect behavior |

## Section 3 Quick Alignment — Three Metric Tiers

- **(i) Effectiveness in addressing the problem:** Unavailable-worker detection time, service downtime (control vs. local edge inference), missed deadline ratio, and transmitted metadata bytes vs. raw stream baseline.
- **(ii) Performance of individual services:** Join latency & heartbeat freshness (`CORE-01`), inference FPS & per-frame p50/p95 latency + precision/recall (`CORE-02`), handover top-1 prediction (`CORE-05`), and forecast MAE / placement decision latency (`CORE-07`).
- **(iii) Overall system performance:** End-to-end event latency (median & p95), cluster throughput, CPU/RAM/bandwidth utilization, and optional energy consumption (measured watts/joules where hardware exposes sensors, or explicitly labeled CPU-time proxy).

## Review 1 countdown (Updated 26 Dec)

- **Dec 27:** Finalize `CORE-02` contract alignment for `src/edge_ai/`, complete `CORE-04` (HTTP + optional LF Edge `NanoMQ` adapter trial), verify team literature notes, and fill [hardware inventory](hardware-inventory.md).
- **Jan 2:** Complete `CORE-06` (local tracking) and `CORE-08` (durable outbox/replay) fixtures (`CORE-05` and `CORE-07` already merged).
- **Jan 3–4:** Execute `INT-01` two-laptop physical LAN vertical slice, record actual LAN resource/latency measurements and preliminary failure observations.
- **Jan 5:** Freeze slides and 9-section report, rehearse 10–12 minute demo, and archive backup logs/recordings.
- **Jan 6–7:** Review 1 presentation & live demo.

## Presentation outline (10–12 minutes, time subject to instructor)

1. Problem description, significance, limitations of existing solutions, and objectives (Section 1).
2. Literature survey, research gap, identified services, and 3-tier performance metrics (Sections 2–3).
3. Edge architecture comparison (including LF Edge `Project EVE`, `EdgeX Foundry`, `Open Horizon`, `NanoMQ`), selected hybrid architecture, and deployment/Docker/K3s plan (Sections 4–5).
4. Preliminary resource management analysis (`CORE-03` + `CORE-07`) and proposed multi-laptop testbed block diagram (Sections 6–7).
5. Live Review 1 prototype demonstration & preliminary observations (`orbit_edge demo`, `CORE-01`/`CORE-03`/`CORE-05`/`CORE-07`, `src/edge_ai/` local detection, and two-laptop `INT-01` if completed) (Section 8).
6. Preliminary failure analysis & live failure demo (401 invalid token, heartbeat timeout, network interruption limits) (Section 9).

## Evidence checklist

- [x] Nine-section Review 1 structure, LF Edge assessment, metrics, and failure matrix prepared
- [x] Single-host starter, `CORE-01` (registry), `CORE-03` (real `psutil` sampler), `CORE-05` (handover), `CORE-07` (scheduler), and `src/edge_ai/` merged on `main`
- [ ] Verified individual literature citations (`research/literature.md`)
- [ ] Physical-node specs filled in [hardware inventory](hardware-inventory.md) and `CORE-02`/`CORE-04`/`CORE-06`/`CORE-08` completed
- [ ] Two-laptop `INT-01` LAN proof with logs and measured RTT/telemetry
- [ ] Preliminary failure demonstration output and rehearsed slides/backup logs
