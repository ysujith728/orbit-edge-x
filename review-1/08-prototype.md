# Initial prototyping and experimentation

## Verified starter observation — 19 December 2026

Execution on a single Windows development host using Python 3.13.2. Synthetic grayscale frames, deterministic threshold detection and real loopback HTTP. Code commit: 10fd8b4. Actual console output:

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

Three tests passed: deterministic moving square detection, schema version rejection, authenticated HTTP plus duplicate handling. The HTTP check also rejected unauthorized snapshot reads and conflicting duplicate content.

## Resource monitoring evidence

Vignesh's [Module 1.3 evidence](../docs/progress/module-1/vignesh.md) reports a controlled physical Windows laptop CPU-load experiment. Median CPU use increased from 5.4% to 26.8%; median headroom score fell from 0.660 to 0.530. The sampler and contracts were merged and verified alongside the starter on 19 December: 36 tests passed. A separate actual sample on the development host reported 12 logical cores, 3.1% CPU, 82.3% RAM usage and score 0.6522. This is local monitoring evidence; scheduler placement is still awaiting integration.

The 20-frame workload delivered 20 retained events; metadata JSON payload was approximately 7.47% of raw grayscale pixel size. These are one-host preliminary observations, sensitive to host load. Actual packet overhead, physical network, model accuracy and baseline end-to-end latency remain unmeasured.

## Reviewed standalone core evidence — 19 December 2026

| Core | Reproduce on main | Reviewed observation |
|---|---|---|
| [CORE-01](../requirements/core/core-01-cluster-membership/BUILD-NOTES.md) | `python -m pytest -q tests/cluster`, `python -m orbit_edge.cluster demo` | [PR #20 merged](https://github.com/ysujith728/orbit-edge-x/pull/20); 21 component tests, three fixture nodes and cameras with active/suspected/offline states and real loopback HTTP lifecycle checks. |
| [CORE-05](../requirements/core/core-05-handover-context/BUILD-NOTES.md) | `python -m pytest -q tests/handover`, `python -m orbit_edge.handover` | [PR #21 merged](https://github.com/ysujith728/orbit-edge-x/pull/21); 19 component tests, 4 correct predictions / 5 labeled synthetic journeys (1 unmapped abstention). |
| [CORE-09](../requirements/core/core-09-command-center/BUILD-NOTES.md) | In `dashboard`: `npm test`, `npm run build`, `npm run test:e2e`, `npm run dev` | [PR #23 merged](https://github.com/ysujith728/orbit-edge-x/pull/23); 23 unit tests, 5 browser tests, production build, 1–5 fixture nodes, stale/absent leader and reconnect checks. |

The combined Python suite reached 76 passing tests. These independent demonstrations support Review 1's initial programming, data processing and failure-analysis requirements. Actual camera association, peer scheduling and the physical two-laptop vertical slice remain dependent on the other component cores.

## Demonstration script

1. Run `python -m unittest discover -s tests -v` on main.
2. Run `python -m orbit_edge demo`; describe generated pixels, threshold detection and HTTP metadata. Inspect reported frames, processing mean, RTT and event count.
3. On authorized Wi-Fi/Ethernet, start Head and worker on different laptops following main README. Run a second worker identity. Query authenticated snapshot and save measured outputs.
4. When CORE-02 is ready, use webcam or consented prerecorded clip to run real edge detection and show actual labeled output. Record model/version/accuracy subset and distinguish the threshold starter.
5. Demonstrate an invalid token (401) and a controlled connection interruption, then restore. The starter has no durable replay; CORE-08 develops that behavior independently.
6. Present the actual results, hardware and review plan; use saved logs if Wi-Fi fails.

## Evidence tracker

| Item | Status | Owner |
|---|---|---|
| Single host source generation and local processing | Verified | Sujith |
| Actual HTTP edge-to-Head transfer (loopback) | Verified | Harshith |
| Two physical nodes, actual network measurements | Pending | Sujith + Harshith |
| Real video processing / consented clip | Pending | Bhavith |
| Hardware telemetry and resource observations | Verified standalone sampler; integrated telemetry pending | Vignesh |
| Standalone handover fixture | Verified; physical handover integration pending | Sujith |
| Standalone dashboard | Verified fixture and mocked API; live Head integration pending | Sujith |
| Scheduler fixture | Pending | Vignesh |
| Failure, replay and quorum tests | Planned | Harshith |

Record run manifest using [evaluation protocol](../research/evaluation.md). Use [hardware inventory](hardware-inventory.md) for the physical testbed.
