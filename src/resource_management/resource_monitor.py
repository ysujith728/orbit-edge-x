"""Sample local worker resources and emit versioned telemetry."""

import argparse
from collections.abc import Callable
from datetime import UTC, datetime
from math import isfinite
from pathlib import Path
from typing import TypeVar
from uuid import uuid4

import psutil
from pydantic import TypeAdapter

from shared._resource_event import NodeId
from shared.telemetry import ResourceTelemetry
from src.resource_management.resource_score import (
    DEFAULT_WEIGHTS,
    ResourceScoreWeights,
    calculate_resource_score,
)

Metric = TypeVar("Metric")


def _read_metric(reader: Callable[[], Metric]) -> Metric | None:
    try:
        return reader()
    except (OSError, psutil.Error, NotImplementedError):
        return None


def sample_resources(
    node_id: str,
    *,
    disk_path: str | Path = ".",
    cpu_interval: float = 0.25,
    weights: ResourceScoreWeights = DEFAULT_WEIGHTS,
) -> ResourceTelemetry:
    """Sample host CPU over a blocking window and read memory and the chosen volume."""
    if not isfinite(cpu_interval) or cpu_interval <= 0:
        raise ValueError("CPU sampling interval must be positive and finite")
    cpu = _read_metric(lambda: psutil.cpu_percent(interval=cpu_interval))
    memory = _read_metric(psutil.virtual_memory)
    cores = _read_metric(psutil.cpu_count)
    usage = _read_metric(lambda: psutil.disk_usage(str(disk_path)))
    memory_percent = memory.percent if memory is not None else None
    return ResourceTelemetry(
        node_id=node_id,
        timestamp=datetime.now(UTC),
        event_id=uuid4(),
        cpu_percent=cpu,
        memory_percent=memory_percent,
        available_memory_mb=memory.available / 1_000_000
        if memory is not None
        else None,
        cpu_cores=cores,
        disk_total_bytes=usage.total if usage is not None else None,
        disk_free_bytes=usage.free if usage is not None else None,
        resource_score=calculate_resource_score(cpu, memory_percent, weights),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node-id", required=True, help="Configured worker ID")
    parser.add_argument("--disk-path", default=".", help="Path on the volume to sample")
    parser.add_argument(
        "--cpu-interval", type=float, default=0.25, help="Window in seconds"
    )
    parser.add_argument("--cpu-weight", type=float, default=DEFAULT_WEIGHTS.cpu)
    parser.add_argument("--memory-weight", type=float, default=DEFAULT_WEIGHTS.memory)
    args = parser.parse_args()
    try:
        node_id = TypeAdapter(NodeId).validate_python(args.node_id)
        telemetry = sample_resources(
            node_id,
            disk_path=args.disk_path,
            cpu_interval=args.cpu_interval,
            weights=ResourceScoreWeights(args.cpu_weight, args.memory_weight),
        )
    except ValueError as error:
        parser.error(str(error))
    print(telemetry.model_dump_json())


if __name__ == "__main__":
    main()
