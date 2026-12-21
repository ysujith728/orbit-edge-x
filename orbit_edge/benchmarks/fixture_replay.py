"""Measure fixture execution and IPC on a matched placement trace."""

import argparse
import csv
import json
import platform
from collections.abc import Iterable
from datetime import UTC, datetime
from multiprocessing import get_context
from multiprocessing.connection import Connection
from pathlib import Path
from statistics import mean, median
from time import perf_counter_ns

from orbit_edge.benchmarks.__main__ import nearest_p95, revision
from orbit_edge.benchmarks.placement_trial import MODES, SCENARIOS, run_trial, workload
from orbit_edge.frames import count_bright_pixels, synthetic_frame

WIDTH, HEIGHT = 256, 192
EXPECTED_BRIGHT_PIXELS = 65
VERSION = 1


def fixture(index: int) -> bytes:
    frame = bytearray(synthetic_frame(index, WIDTH, HEIGHT))
    frame[index % WIDTH] = 255
    return bytes(frame)


def infer(frame: bytes, stride: int) -> int:
    if len(frame) != WIDTH * HEIGHT or stride not in (1, 2, 4):
        raise ValueError("unsupported fixture frame")
    if stride == 1:
        return count_bright_pixels(frame)
    sampled = b"".join(
        frame[row : row + WIDTH : stride]
        for row in range(0, len(frame), WIDTH * stride)
    )
    return count_bright_pixels(sampled) * stride**2


def execute_remote(conn: Connection) -> None:
    with conn:
        while True:
            try:
                job_id, frame, stride = conn.recv()
            except EOFError:
                return
            conn.send((VERSION, job_id, infer(frame, stride)))


def measure(conn: Connection, rows: Iterable, mode: str) -> tuple[list[dict], float]:
    results = []
    trial_start = perf_counter_ns()
    for index, planned in enumerate(rows):
        sample = {
            "task_id": planned.task_id,
            "source_node": planned.source_node,
            "chosen_node": planned.chosen_node,
            "admission": planned.reason,
            "profile_stride": None,
            "latency_ms": None,
            "exact_count": None,
            "ipc_frame_bytes": 0,
        }
        if planned.chosen_node is not None:
            frame = fixture(index)
            quality = planned.assumed_quality
            stride = 4 if quality <= 0.75 else 2 if quality <= 0.84 else 1
            remote = mode == "central" or planned.chosen_node != planned.source_node
            start = perf_counter_ns()
            if remote:
                conn.send((planned.task_id, frame, stride))
                if not conn.poll(5):
                    raise TimeoutError("fixture IPC response timed out")
                version, task_id, count = conn.recv()
                if (version, task_id) != (VERSION, planned.task_id):
                    raise ValueError("fixture IPC result did not match the request")
            else:
                count = infer(frame, stride)
            sample.update(
                profile_stride=stride,
                latency_ms=(perf_counter_ns() - start) / 1_000_000,
                exact_count=count == EXPECTED_BRIGHT_PIXELS,
                ipc_frame_bytes=len(frame) if remote else 0,
            )
        results.append(sample)
    return results, (perf_counter_ns() - trial_start) / 1_000_000_000


def replay(output: Path, *, repeats: int, jobs: int) -> list[dict]:
    if not 1 <= repeats <= 10 or not 12 <= jobs <= 500:
        raise ValueError("use 1–10 repeats and 12–500 jobs")
    output.mkdir(parents=True, exist_ok=True)
    context = get_context("spawn")
    parent, child = context.Pipe()
    worker = context.Process(target=execute_remote, args=(child,))
    worker.start()
    child.close()
    summaries = []
    try:
        for stride in (1, 2, 4):
            frame = fixture(stride)
            infer(frame, stride)
            parent.send(("warmup", frame, stride))
            if not parent.poll(5) or parent.recv()[:2] != (VERSION, "warmup"):
                raise RuntimeError("fixture IPC warm-up failed")
        with (output / "replay-tasks.jsonl").open("w", encoding="utf-8") as records:
            for scenario in SCENARIOS:
                for seed in range(repeats):
                    arrivals = workload(seed, jobs, workers=4)
                    offset = seed % len(MODES)
                    for mode in (*MODES[offset:], *MODES[:offset]):
                        run_id = f"{scenario}-4-{seed}-{mode}"
                        plan = run_trial(
                            arrivals, worker_count=4, mode=mode, scenario=scenario
                        )
                        rows, wall_seconds = measure(parent, plan, mode)
                        for row in rows:
                            records.write(json.dumps({"run_id": run_id, **row}) + "\n")
                        latencies = [
                            r["latency_ms"] for r in rows if r["latency_ms"] is not None
                        ]
                        exact = [
                            int(r["exact_count"])
                            for r in rows
                            if r["exact_count"] is not None
                        ]
                        summaries.append(
                            {
                                "run_id": run_id,
                                "scenario": scenario,
                                "seed": seed,
                                "mode": mode,
                                "offered": jobs,
                                "executed": len(latencies),
                                "not_admitted_by_model": jobs - len(latencies),
                                "execution_p50_ms": median(latencies)
                                if latencies
                                else None,
                                "execution_p95_ms": nearest_p95(latencies),
                                "total_wall_seconds": wall_seconds,
                                "serial_jobs_per_second": len(latencies) / wall_seconds,
                                "ipc_frame_bytes": sum(
                                    r["ipc_frame_bytes"] for r in rows
                                ),
                                "exact_pixel_count_ratio": mean(exact)
                                if exact
                                else None,
                            }
                        )
    finally:
        parent.close()
        worker.join(timeout=5)
        if worker.is_alive():
            worker.terminate()
            worker.join(timeout=5)
    if worker.exitcode != 0:
        raise RuntimeError("fixture worker did not shut down cleanly")
    with (output / "replay-runs.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    manifest = {
        "schema_version": VERSION,
        "revision": revision(),
        "timestamp": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "os": platform.platform(),
        "processor": platform.processor(),
        "topology": "single host, serial execution with one IPC subprocess",
        "synthetic": True,
        "workers_in_placement_trace": 4,
        "repeats": repeats,
        "jobs_per_run": jobs,
        "resolution": [WIDTH, HEIGHT],
        "fixture_expected_bright_pixels": EXPECTED_BRIGHT_PIXELS,
        "limitations": [
            "Admission, outage, and chosen worker come from the synthetic placement trace.",
            "Actual timings cover isolated serial inference and IPC for admitted jobs only.",
            "Frame bytes exclude IPC framing and response bytes. This is not LAN traffic.",
            "Exact bright-pixel count is a fixture check, not object-detection accuracy.",
        ],
    }
    (output / "replay-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return summaries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=120)
    args = parser.parse_args()
    try:
        result = replay(args.output, repeats=args.repeats, jobs=args.jobs)
    except ValueError as error:
        parser.error(str(error))
    print(f"Wrote {len(result)} measured fixture replay trials to {args.output}")


if __name__ == "__main__":
    main()
