"""Compute a weighted CPU and RAM headroom score."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ResourceScoreWeights:
    cpu: float = 0.6
    memory: float = 0.4

    def __post_init__(self) -> None:
        if any(not isfinite(w) or w < 0 for w in (self.cpu, self.memory)):
            raise ValueError("CPU and memory weights must be finite and nonnegative")
        if max(self.cpu, self.memory) == 0:
            raise ValueError("At least one weight must be positive")


DEFAULT_WEIGHTS = ResourceScoreWeights()


def _headroom(percent: float | None) -> float:
    if percent is None or not 0 <= percent <= 100:
        return 0.0
    return (100 - percent) / 100


def calculate_resource_score(
    cpu_percent: float | None,
    memory_percent: float | None,
    weights: ResourceScoreWeights = DEFAULT_WEIGHTS,
) -> float:
    """Return a score from zero to one. Unknown utilization earns no headroom."""
    scale = max(weights.cpu, weights.memory)
    cpu_weight = weights.cpu / scale
    memory_weight = weights.memory / scale
    return (
        cpu_weight * _headroom(cpu_percent) + memory_weight * _headroom(memory_percent)
    ) / (cpu_weight + memory_weight)
