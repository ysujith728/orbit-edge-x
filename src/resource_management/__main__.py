import argparse
from functools import partial
from itertools import islice

import psutil

from src.resource_management.resource_monitor import _read_metric, sample_resources
from src.resource_management.runtime import WorkloadMetrics, periodic_samples


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Emit periodic worker telemetry as JSON lines"
    )
    parser.add_argument("--node-id", required=True)
    parser.add_argument("--disk-path", default=".")
    parser.add_argument("--samples", type=int, default=3)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")

    def sensors() -> WorkloadMetrics:
        battery = _read_metric(psutil.sensors_battery)
        return WorkloadMetrics(battery_percent=battery.percent if battery else None)

    host = partial(sample_resources, disk_path=args.disk_path)
    for sample in islice(
        periodic_samples(args.node_id, host=host, workload=sensors), args.samples
    ):
        print(sample.model_dump_json(), flush=True)


if __name__ == "__main__":
    main()
