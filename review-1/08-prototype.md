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
| Scheduler and handover fixture | Pending | Vignesh + Sujith |
| Failure, replay and quorum tests | Planned | Harshith |

Record run manifest using [evaluation protocol](../research/evaluation.md). Use [hardware inventory](hardware-inventory.md) for the physical testbed.
