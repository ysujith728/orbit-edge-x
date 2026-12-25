"""Export trial manifests, modeled outcomes, and measured allocator timings."""

import argparse
import csv
import json
import platform
import subprocess
from dataclasses import asdict
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from statistics import mean, median

from orbit_edge.benchmarks.placement_trial import (
    DEADLINE_MS,
    GOODPUT_BYTES_S,
    LINK_MS,
    MODES,
    PAYLOAD_BYTES,
    PROFILE_CONFIG,
    QUEUE_LIMIT,
    SCENARIOS,
    run_trial,
    workload,
)


def nearest_p95(values):
    return sorted(values)[ceil(len(values) * 0.95) - 1] if values else None


def revision():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def report(
    output: Path, repetitions: int, count: int, worker_sizes: list[int]
) -> list[dict]:
    output.mkdir(parents=True, exist_ok=True)
    summaries = []
    with (output / "tasks.jsonl").open("w", encoding="utf-8") as samples:
        for workers in worker_sizes:
            for scenario in SCENARIOS:
                for seed in range(repetitions):
                    jobs = workload(seed, count, workers)
                    # Rotate policy order to distribute first-run effects.
                    offset = seed % len(MODES)
                    for mode in (*MODES[offset:], *MODES[:offset]):
                        outcomes = run_trial(jobs, workers, mode, scenario)
                        run_id = f"{scenario}-{workers}-{seed}-{mode}"
                        for row in outcomes:
                            samples.write(
                                json.dumps({"run_id": run_id, **asdict(row)}) + "\n"
                            )
                        latency = [
                            row.modeled_completion_ms
                            for row in outcomes
                            if row.modeled_completion_ms is not None
                        ]
                        quality = [
                            row.assumed_quality
                            for row in outcomes
                            if row.assumed_quality is not None
                        ]
                        finished = [
                            row.arrival_ms + row.modeled_completion_ms
                            for row in outcomes
                            if row.modeled_completion_ms is not None
                        ]
                        elapsed_ms = (
                            max(finished + [jobs[-1].arrival_ms]) - jobs[0].arrival_ms
                        )
                        summaries.append(
                            {
                                "run_id": run_id,
                                "mode": mode,
                                "workers": workers,
                                "scenario": scenario,
                                "seed": seed,
                                "offered": len(jobs),
                                "completed": len(latency),
                                "missed": len(jobs) - len(latency),
                                "modeled_latency_p50_ms": median(latency)
                                if latency
                                else None,
                                "modeled_latency_p95_ms": nearest_p95(latency),
                                "modeled_throughput_per_second": len(latency)
                                * 1000
                                / max(1, elapsed_ms),
                                "modeled_payload_bytes": sum(
                                    row.modeled_payload_bytes for row in outcomes
                                ),
                                "assumed_quality_mean": mean(quality)
                                if quality
                                else None,
                                "allocator_wall_p95_us": nearest_p95(
                                    [row.allocator_wall_us for row in outcomes]
                                ),
                            }
                        )
    with (output / "runs.csv").open("w", encoding="utf-8", newline="") as table:
        writer = csv.DictWriter(table, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    manifest = {
        "schema_version": 1,
        "revision": revision(),
        "utc_completed": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "os": platform.platform(),
        "processor": platform.processor(),
        "topology": "single-process synthetic source and worker model",
        "synthetic": True,
        "worker_sizes": worker_sizes,
        "repetitions": repetitions,
        "jobs_per_trial": count,
        "modes": MODES,
        "scenarios": SCENARIOS,
        "model": {
            "deadline_ms": DEADLINE_MS,
            "payload_bytes": PAYLOAD_BYTES,
            "link_rtt_ms": LINK_MS,
            "goodput_bytes_per_second": GOODPUT_BYTES_S,
            "queue_limit": QUEUE_LIMIT,
            "profiles": PROFILE_CONFIG.model_dump(),
        },
        "limitations": [
            "Only allocator wall time is measured. Completion, throughput, bytes and quality are modeled.",
            "Worker admission is disabled during the outage. In-flight failures, retries and quorum are unmodeled.",
            "No cameras, transport, model inference, annotated dataset or hardware failover were used.",
        ],
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return summaries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=120)
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 2, 3, 4])
    args = parser.parse_args()
    if not 1 <= args.repeats <= 20 or not 6 <= args.jobs <= 1000:
        parser.error("repeats must be 1–20 and jobs must be 6–1000")
    if len(set(args.workers)) != len(args.workers) or any(
        not 1 <= size <= 4 for size in args.workers
    ):
        parser.error("worker sizes must be unique and within 1–4")
    results = report(args.output, args.repeats, args.jobs, args.workers)
    print(f"Wrote {len(results)} synthetic trials to {args.output}")


if __name__ == "__main__":
    main()
