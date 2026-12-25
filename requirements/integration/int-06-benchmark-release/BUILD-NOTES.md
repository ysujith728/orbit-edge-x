# INT-06 — Benchmark and release evidence

Fixture benchmark verified · owner Vignesh · reviewer Bhavith

On 21 December 2026, a fresh Windows CPython 3.11.18 environment ran revision `10ea4a3` with the repo's pinned dependencies. Fifteen scheduler, policy, and benchmark tests passed. The real starter HTTP demo exchanged 20 fixture events on loopback. The benchmark ran four placement modes, nominal and worker-outage scenarios, one through four logical workers, three seeded repeats, and 120 matched arrivals per setting. That produced 96 trials and 11,520 task records. Policy order rotates by seed.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/scheduler tests/policy tests/integration/test_placement_benchmark.py
python -m orbit_edge demo
python -m orbit_edge.benchmarks --output benchmark-evidence
python -m pip install matplotlib
python -m orbit_edge.benchmarks.plot benchmark-evidence
```

The output includes a revision/environment manifest, per-run CSV, per-task JSONL with correlation IDs, and two PNG plots. The plot shows the median across repeats. The worker-outage scenario stops admitting work to worker 0 between one-third and one-half of the arrivals. The queue model does not interrupt in-flight tasks.

### Four-worker pilot

Median of three repetitions per condition. Latency, misses and payload bytes below are modeled. Allocator timings were measured locally and include observation processing, policy and candidate construction, allocation, and simulated queue updates.

| Scenario | Policy | Modeled p95 latency (ms) | Modeled missed jobs / 120 | Modeled payload bytes | Measured allocator p95 (µs) |
| --- | --- | ---: | ---: | ---: | ---: |
| Nominal | Central | 644 | 41 | 3,555,000 | 24.7 |
| Nominal | Independent | 621 | 11 | 0 | 26.7 |
| Nominal | Static | 302 | 0 | 4,095,000 | 378.2 |
| Nominal | Predictive + adaptive | 260 | 0 | 1,755,000 | 512.6 |
| Worker outage | Central | 644 | 41 | 3,555,000 | 24.0 |
| Worker outage | Independent | 615 | 21 | 0 | 24.6 |
| Worker outage | Static | 307 | 0 | 4,320,000 | 321.8 |
| Worker outage | Predictive + adaptive | 277 | 0 | 2,340,000 | 554.5 |

Predictive with adaptation shows lower modeled completion latency than static in this fixture, with higher measured allocator time. The comparison combines forecasting and quality adaptation. Real detector quality and a separate ablation are needed before attributing a measured gain. Report assumed quality as a fixture parameter and measured precision/recall only when labeled clips are available.

### SOR acceptance audit

| SOR | Evidence and remaining gate |
| --- | --- |
| 00 | Integrated physical experiment and comparison pending. |
| 01 | C01 standalone accepted. Live two-machine validation tracked in INT-01/02. |
| 02 | Real host CPU/RAM samples and fixture runtime profiling in C03. Worker-side timing exchange pending. |
| 03 | Forecast, filter, reasons, reservation and baseline tests in C07. Live scheduling evidence pending INT-02/04. |
| 04 | Starter pixels are synthetic. Camera, real model and CPU fallback blocked on C02. |
| 05 | Real local tracker evidence blocked on C06 and INT-03. |
| 06 | Real cross-camera association evidence blocked on C10 and INT-03. |
| 07 | C05 standalone accepted. Integrated handover comparison pending INT-03. |
| 08 | C11 fixture validates quality floor and hysteresis. Real calibration and execution pending C02/INT-04. |
| 09 | Real peer task/result and timeout proof blocked on C04/INT-04. |
| 10 | Durable disconnected replay proof blocked on C08/INT-05. |
| 11 | Three-voter election/fencing proof blocked on C12/INT-05. |
| 12 | C09 standalone accepted. INT-02 verified synthetic worker data over real loopback dashboard transport. Physical telemetry pending. |
| 13 | Reproducible fixture setup verified. Multi-host deployment and rollback blocked on C12/INT-05. |
| 14 | Fixture runs and allocator timings recorded. Matched physical runs, detector accuracy, bandwidth, and physical recovery unavailable until accepted INT-01–05. |
| 15 | Selective rescue with real portable tasks blocked on INT-04/05. |
| 16 | Physical NanoMQ comparison blocked on C04. |
| 17 | Reproduction manifest, plot and demo sequence available. Team evidence and final report sign-off pending. |

### Physical pilot sequence

1. Pin accepted INT-01 through INT-05 and C11 revisions and record hardware, dependency versions, permissions, network and model checksums.
2. Run the starter smoke test, then reproduce the fixture comparison and verify the manifest. Check cross-component version and correlation IDs in the approved local integration logs.
3. Use the same consented clips, model, device count and load for all physical variants. Run a warm-up and three measured 60-second trials per available mode. Save observed latency distributions, throughput, actual interface bytes, quality, and losses.
4. Use agreed fault windows to remove a worker, test leader loss and no-majority, then restore. Verify worker progress, freshness, fences, replay and UI resnapshot. Record any unavailable conditions.
5. Review the SOR audit against physical outputs and update the team report and demo. Keep the release issue open until reviewed evidence supports sign-off.

### Measured fixture replay

A separate clean Python 3.11.18 run at revision `0481a5a` passed 96 tests and the starter HTTP demo. It regenerated the 96 modeled trials and ran 24 measured fixture replays of the same four modes with matched inputs at four logical workers. The replay runs actual pixel processing and a real interprocess pipe. It follows the simulated admission and placement trace, so timings cover serial execution and IPC for admitted jobs only.

```sh
python -m orbit_edge.benchmarks --output benchmark-evidence
python -m orbit_edge.benchmarks.fixture_replay --output benchmark-evidence
python -m orbit_edge.benchmarks.plot benchmark-evidence
```

The replay writes `replay-manifest.json`, `replay-runs.csv`, `replay-tasks.jsonl`, and the plotting command produces `fixture-replay.png`. Each replay shares the fixture job IDs with its placement trace. The receiver echoed the request ID and version before the sample was recorded. Medians below are over three nominal runs per mode.

| Mode | Executed / 120 | Measured execution and IPC p95 (ms) | Raw frame bytes sent through IPC | Exact bright-pixel count |
| --- | ---: | ---: | ---: | ---: |
| Central | 79 | 7.660 | 3,883,008 | 100% |
| Independent | 109 | 6.851 | 0 | 100% |
| Static | 120 | 7.415 | 4,472,832 | 100% |
| Predictive + adaptive | 120 | 5.153 | 1,916,928 | 33.3% |

The adaptive mode processed downsampled frames. It ran faster in this fixture and frequently missed a deliberately planted one-pixel feature. That exact-count check measures only the synthetic fixture. Admission counts come from the model. The outage runs suppress admissions to a worker in the trace, so they do not measure recovery from an actual worker or Head outage.

### Release availability

| Gate | Status as checked on 21 December 2026 |
| --- | --- |
| C11 | Accepted in [PR #28](https://github.com/ysujith728/orbit-edge-x/pull/28). |
| INT-01 | [#14](https://github.com/ysujith728/orbit-edge-x/issues/14) open. Required two-laptop camera/transport evidence unavailable. |
| INT-02 | [PR #29](https://github.com/ysujith728/orbit-edge-x/pull/29) ready for review with real host telemetry and a verified loopback failure/rejoin. Multi-laptop data pending. |
| INT-03 | [#16](https://github.com/ysujith728/orbit-edge-x/issues/16) open. Integrated tracking and handover evidence unavailable. |
| INT-04 | [#17](https://github.com/ysujith728/orbit-edge-x/issues/17) open. Real peer offload and fallback evidence unavailable. |
| INT-05 | [#18](https://github.com/ysujith728/orbit-edge-x/issues/18) open. Physical quorum and recovery evidence unavailable. |

The code, manifests, and report can be reviewed now. Track unavailable evidence and team sign-off in #19 until the integration gates are accepted.
