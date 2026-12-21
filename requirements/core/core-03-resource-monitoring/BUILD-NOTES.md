# CORE-03 — Build notes

Independent monitoring and profiling ready for review · owner Vignesh · reviewer Sujith

The original sampler, task schemas and score remain compatible with [PR #1](https://github.com/ysujith728/orbit-edge-x/pull/1). The periodic payload extends the existing schema with a per-collector sequence and optional workload measurements. Sequence starts at zero for each new collector. Consumers must handle reconnection/session resets at the transport boundary.

Run `python -m pytest -q tests/resource_management` and `python -m src.resource_management --node-id c03-demo --samples 2`. On 21 December 2026, 36 tests passed on Windows with Python 3.11. A real 20-logical-core device yielded sequence 0 and 1 with 2.002 s between timestamps, CPU 15.5% and 5.3%, and battery 20%. No workload or GPU source was connected, so those measurements were null.

The injected profile test runs one warmup and two measured requests of 10 ms and 30 ms. Its expected p50 is 20 ms, p95 is 30 ms, and throughput is 50 work items/s. Those results come from an injected clock. Actual detector calibration depends on the camera inference core and live exchange belongs to INT-01 and INT-02.
