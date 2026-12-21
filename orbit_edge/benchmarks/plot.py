"""Plot run-level simulated outcomes separately from wall-clock measurements."""

import argparse
import csv
from pathlib import Path
from statistics import median

from orbit_edge.benchmarks.placement_trial import MODES, SCENARIOS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="Output directory of orbit_edge.benchmarks"
    )
    args = parser.parse_args()
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        parser.error("install matplotlib to generate the PNG plots")

    replay_path = args.directory / "replay-runs.csv"
    if replay_path.is_file():
        with replay_path.open(encoding="utf-8", newline="") as data:
            replay_rows = list(csv.DictReader(data))
        figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
        for axis, scenario in zip(axes, SCENARIOS):
            values = [
                median(float(row["execution_p95_ms"]) for row in matching)
                if matching
                else float("nan")
                for mode in MODES
                for matching in [
                    [
                        r
                        for r in replay_rows
                        if r["mode"] == mode
                        and r["scenario"] == scenario
                        and r["execution_p95_ms"]
                    ]
                ]
            ]
            axis.bar(MODES, values, color=["#425b76", "#5d7290", "#4b83ad", "#238078"])
            axis.set_title(scenario)
            axis.set_ylabel("Execution and IPC p95 (ms)")
            axis.grid(axis="y", alpha=0.25)
        figure.suptitle(
            "Measured serial fixture replay on one host · median across runs"
        )
        figure.savefig(args.directory / "fixture-replay.png", dpi=180)
        plt.close(figure)
    with (args.directory / "runs.csv").open(encoding="utf-8", newline="") as data:
        rows = list(csv.DictReader(data))
    sizes = sorted({int(row["workers"]) for row in rows})
    for scenario in SCENARIOS:
        figure, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
        for axis, metric, label in zip(
            axes,
            ("modeled_latency_p95_ms", "missed", "allocator_wall_p95_us"),
            (
                "Modeled p95 latency (ms)",
                "Modeled missed jobs",
                "Allocator wall p95 (µs)",
            ),
        ):
            for mode in MODES:
                medians = []
                for size in sizes:
                    values = [
                        float(row[metric])
                        for row in rows
                        if row["mode"] == mode
                        and row["scenario"] == scenario
                        and int(row["workers"]) == size
                        and row[metric]
                    ]
                    medians.append(median(values) if values else float("nan"))
                axis.plot(sizes, medians, marker="o", label=mode)
            axis.set_xticks(sizes)
            axis.set_xlabel("Logical workers")
            axis.set_ylabel(label)
            axis.grid(alpha=0.25)
        axes[-1].set_yscale("log")
        figure.legend(
            *axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=4
        )
        figure.suptitle(f"ORBIT-EDGE X synthetic trials · {scenario}")
        figure.savefig(args.directory / f"{scenario}.png", dpi=180)
        plt.close(figure)


if __name__ == "__main__":
    main()
