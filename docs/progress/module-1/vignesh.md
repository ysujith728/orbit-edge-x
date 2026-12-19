# Module 1.3 — Resource monitoring

Vignesh · Foundation milestone · 17 December 2026 · [Pull request #1](https://github.com/ysujith728/orbit-edge-x/pull/1)

The worker can take a standalone host sample and serialize it as version 1 telemetry. The task assignment and status schemas are available for the Module 2 scheduler and worker. The telemetry collector runs locally without a broker or Head node.

## Run locally

From the repository root in a Python 3.11 virtual environment, install the versions used to validate this component and run the checks.

```sh
python -m pip install psutil==7.2.2 pydantic==2.14.4 pytest==9.2.0 ruff==0.17.7
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
python -m src.resource_management.resource_monitor --node-id worker-1 --disk-path . --cpu-interval 1
```

The sampler emits one JSON object. Supply the configured worker ID with `--node-id` and set `--disk-path` to a path on the volume that holds the worker's clips. By default, the CPU window is 0.25 seconds and the sampled volume is the one containing the working directory. Call `sample_resources()` to collect the same payload from Python. The CPU window blocks the calling thread.

## Scoring and payloads

- The score is a weighted average of CPU and RAM headroom. Each valid reading contributes `1 - utilization_percent / 100`. The default CPU and RAM weights are 0.6 and 0.4. Pass `--cpu-weight` and `--memory-weight` to adjust priorities. Weights are normalized and at least one must be positive.
- Unavailable readings serialize as JSON `null`. A missing CPU or RAM reading contributes zero headroom while retaining its configured weight. Measured zero utilization contributes full headroom. A higher score indicates more relative capacity.
- CPU cores are logical cores. Available RAM uses decimal MB (1,000,000 bytes). Disk total and free space are bytes for the chosen volume. Reported cores, free RAM, and disk space can support later eligibility checks. The score uses CPU and RAM percentages.
- The proposed telemetry topic is `orbit/nodes/{node_id}/telemetry`. Resource messages use a configured `node_id`, version 1, a UUID `event_id`, and a UTC timestamp. Task assignments have a separate `task_id`, a positive integer `attempt_id`, a portable `clip_id`, and a `task_type`. Status reports carry the same task and attempt IDs, a state, and an optional error. Confirm wire compatibility with the team in review.

## Controlled CPU load

A standalone Windows run on an Intel Core i7-12700H with 20 logical cores used the default score weights, eight bounded CPU load processes, and three one-second samples per phase. The host had normal background activity.

| Phase | CPU % | RAM % | Score |
| --- | ---: | ---: | ---: |
| Before | 8.9 | 76.9 | 0.639 |
| Before | 2.6 | 77.0 | 0.676 |
| Before | 5.4 | 76.9 | 0.660 |
| During | 35.2 | 77.1 | 0.480 |
| During | 26.8 | 77.2 | 0.530 |
| During | 26.7 | 77.1 | 0.531 |

The median score fell from 0.660 to 0.530 while median CPU use rose from 5.4% to 26.8%. This run measures how the local score responds to CPU pressure. Placement latency, makespan, bandwidth, and workload balance require the integrated testbed. The weekly video link is pending.

To reproduce, run the following Python script from the repository root with the same environment. Each load process has its own eight-second time limit, and the script cleans up the child processes.

```python
import subprocess
import sys
import time

import psutil

from src.resource_management.resource_monitor import sample_resources


def measure(phase):
    for _ in range(3):
        sample = sample_resources("demo-worker", cpu_interval=1)
        print(
            phase,
            sample.cpu_percent,
            sample.memory_percent,
            round(sample.resource_score, 3),
        )


if __name__ == "__main__":
    workers = min(8, max(1, (psutil.cpu_count() or 2) // 2))
    print(f"Logical cores: {psutil.cpu_count()}, load processes: {workers}")
    measure("before")
    processes = []
    try:
        for _ in range(workers):
            processes.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        "-c",
                        "import time\nend = time.monotonic() + 8\nwhile time.monotonic() < end: pass",
                    ]
                )
            )
        time.sleep(0.75)
        measure("during")
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
            process.wait()
```

## Research notes

- Varghese et al. present edge-node discovery and provisioning for offloading requests from the cloud. This motivates collecting comparable telemetry across workers. Their platform leaves the choice of a laptop video-placement heuristic for our testbed open. [Edge-as-a-Service](https://arxiv.org/abs/1710.10090)
- Wang et al. use resource availability to provision and vertically scale workloads on one edge node. This informs local headroom measurement. Choosing among several eligible workers is the next question for our testbed. [ENORM](https://arxiv.org/abs/1709.04061)
- Gog et al. use incremental min-cost max-flow to place tasks and evaluate placement latency with a large Google cluster trace. Placement latency is also useful in our smaller LAN testbed, where link quality and local clip availability affect placement. [Firmament](https://www.usenix.org/conference/osdi16/technical-sessions/presentation/gog)

The experiment question for the scheduling milestone is whether a fresh CPU and RAM score improves makespan or balances load compared with round-robin for identical prerecorded jobs on heterogeneous laptops. Measure placement latency and use matched clips, worker eligibility, and load.
