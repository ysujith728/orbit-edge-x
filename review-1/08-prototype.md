# Initial prototyping and experimentation (Review 1)

This document summarizes **Review 1 (`M01`–`M03`) prototyping and preliminary experimental observations** on `main`, matching Section 8 of the instructor rubric.

## 1. Verified starter observation — Single-Host HTTP Prototype

Execution on a single Windows development host using synthetic grayscale frames, deterministic threshold detection, and real loopback HTTP (`python -m orbit_edge demo`):

```json
{
  "mode": "single-host HTTP; synthetic input",
  "source": "synthetic grayscale pixels; threshold baseline",
  "node": "fixture-worker",
  "frames": 20,
  "metadata_payload_bytes": 4590,
  "raw_pixel_bytes": 61440,
  "mean_processing_ms": 0.135,
  "mean_http_round_trip_ms": 2.921,
  "head_retained_events": 20
}
```

- **Bandwidth observation (preliminary):** For the 20-frame synthetic workload, emitted metadata JSON (`4,590 B`) was **~7.47%** of raw grayscale pixel payload (`61,440 B`). These are single-host loopback observations; physical LAN packet overhead and real video codec rates remain to be measured in `INT-01`.
- **Starter verification:** 3 `unittest` checks verify deterministic moving-square detection, envelope schema validation, authenticated HTTP ingestion, duplicate handling, and rejection of unauthorized (`401`) or conflicting requests.

## 2. Resource monitoring evidence (`CORE-03`)

Vignesh's [Module 1.3 evidence](../docs/progress/module-1/vignesh.md) (`PR #27`, `src/resource_management/`) measured a controlled physical Windows laptop CPU-load experiment (Intel Core i7-12700H, 20 logical cores, 8 bounded CPU load processes):

| Phase | Median CPU % | Median RAM % | Median Headroom Score |
|---|---|---|---|
| Idle baseline | 5.4% | 76.9% | 0.660 |
| Loaded (8 processes) | 26.8% | 77.2% | 0.530 |

This demonstrates real host telemetry collection (`psutil`) and dynamic headroom scoring under CPU pressure.

## 3. Verified Review 1 core modules on `main`

| Core | Scope | Reproduce on `main` | Verified observation |
|---|---|---|---|
| [CORE-01](../requirements/core/core-01-cluster-membership/BUILD-NOTES.md) | Authenticated cluster registration & heartbeat lifecycle | `python -m pytest -q tests/cluster` · `python -m orbit_edge.cluster demo` | [PR #20 merged](https://github.com/ysujith728/orbit-edge-x/pull/20); 21 tests pass covering active, suspected, and offline node states plus loopback HTTP lifecycle checks |
| [CORE-02](../requirements/core/core-02-camera-inference/PRD.md) (`src/edge_ai/`) | Local video/webcam capture & YOLO object detection | `python -m pytest -q tests/edge_ai` | [PR #32 merged](https://github.com/ysujith728/orbit-edge-x/pull/32); OpenCV capture and CPU YOLO adapter (`YoloDetector`, `InferenceRunner`) verified with unit tests (live clip accuracy & contract check pending `#3` closure) |
| [CORE-03](../requirements/core/core-03-resource-monitoring/BUILD-NOTES.md) | Periodic resource telemetry & capability profiling | `python -m pytest -q tests/resource_management` · `python -m src.resource_management` | [PR #27 merged](https://github.com/ysujith728/orbit-edge-x/pull/27); real `psutil` sampling, scoring, and runtime emission verified |
| [CORE-05](../requirements/core/core-05-handover-context/BUILD-NOTES.md) | Topology-based camera handover hints | `python -m pytest -q tests/handover` · `python -m orbit_edge.handover` | [PR #21 merged](https://github.com/ysujith728/orbit-edge-x/pull/21); 19 tests pass with 4/5 correct predictions and 1 explicit unmapped abstention on synthetic journeys |
| [CORE-07](../requirements/core/core-07-placement-forecast/BUILD-NOTES.md) | Static, reactive, and predictive task placement | `python -m pytest -q tests/scheduler` · `python -m orbit_edge.scheduler --mode predictive` | [PR #26 merged](https://github.com/ysujith728/orbit-edge-x/pull/26); 9 tests pass; on synthetic rising-CPU fixture (`10%→25%→40%`), predictive mode shifts placement from `worker-a` (`0.56875` forecast pressure) to `worker-b` (`0.47875`) |

## 4. Review 1 demonstration script

1. Run `python -m unittest discover -s tests -v` and `python -m pytest -q` on `main` to confirm the baseline suite passes.
2. Run `python -m orbit_edge demo` to show synthetic frame generation, threshold detection, HTTP metadata transmission, and payload byte comparison.
3. Run `python -m orbit_edge.cluster demo`, `python -m src.resource_management`, and `python -m orbit_edge.scheduler --mode predictive` (plus `--mode static` and `--mode reactive`) to demonstrate membership, real host resource sampling, and predictive placement.
4. Run `src/edge_ai/` on a consented video clip or local webcam to demonstrate real edge AI object detection emitting JSON metadata (distinguishing it from the synthetic threshold starter).
5. When `INT-01` and `CORE-04` are ready (due Jan 4), run Head and Worker across two physical laptops over the authorized LAN (plus optional LF Edge `NanoMQ` transport comparison) and save measured RTT/delivery logs.
6. Demonstrate preliminary failure behavior: invalid token rejection (`401`), worker heartbeat timeout (`active → suspected → offline`), and controlled connection drop (noting durable replay is scoped in `CORE-08`).

## 5. Review 1 evidence tracker

| Item | Status | Owner |
|---|---|---|
| Single-host source generation, detection & HTTP transfer | Verified | Sujith |
| Real host resource telemetry (`CORE-03`) | Verified | Vignesh |
| Predictive placement fixture (`CORE-07`) | Verified | Vignesh |
| Cluster membership & handover fixtures (`CORE-01`, `CORE-05`) | Verified | Sujith |
| Local video capture & YOLO adapter (`src/edge_ai/`) | Merged (`PR #32`); contract check pending (`#3`) | Bhavith |
| HTTP peer/transport & optional NanoMQ adapter (`CORE-04`) | Pending (`#5`) | Harshith |
| Local tracking & durable offline outbox (`CORE-06`, `CORE-08`) | Pending (`#7`, `#9`) | Bhavith / Harshith |
| Two physical laptops LAN vertical slice (`INT-01`) | Pending (`#14`, target Jan 4) | Sujith + All |

Record physical run manifests using [evaluation protocol](../research/evaluation.md) and laptop specs in [hardware inventory](hardware-inventory.md).
