"""Bounded per-run counters for comparable static and adaptive trials."""

from collections import Counter

from pydantic import BaseModel, ConfigDict, Field

from orbit_edge.handover.models import Identifier, Timestamp


class RunManifest(BaseModel):
    model_config = ConfigDict(frozen=True)
    run_id: Identifier
    revision: str
    mode: Identifier
    topology: str
    workload: str
    started_at_ms: Timestamp
    synthetic: bool


class RunSummary(BaseModel):
    manifest: RunManifest
    observations: Timestamp
    profile_switches: Timestamp
    dropped_frames: Timestamp
    measured_latency_samples: Timestamp
    mean_inference_ms: float | None
    profile_counts: dict[str, int] = Field(default_factory=dict)


class RunMetrics:
    def __init__(self, manifest: RunManifest):
        self.manifest = manifest
        self._profiles: Counter[str] = Counter()
        self._last_profile = None
        self._switches = 0
        self._dropped = 0
        self._inference_count = 0
        self._inference_total = 0.0

    def record(
        self,
        profile_id: str,
        *,
        dropped_frames: int = 0,
        inference_ms: float | None = None,
    ) -> None:
        from math import isfinite

        if dropped_frames < 0 or (
            inference_ms is not None
            and (not isfinite(inference_ms) or inference_ms < 0)
        ):
            raise ValueError("invalid observed metrics")
        self._profiles[profile_id] += 1
        self._switches += int(
            self._last_profile is not None and self._last_profile != profile_id
        )
        self._last_profile = profile_id
        self._dropped += dropped_frames
        if inference_ms is not None:
            self._inference_count += 1
            self._inference_total += inference_ms

    def summary(self) -> RunSummary:
        return RunSummary(
            manifest=self.manifest,
            observations=self._profiles.total(),
            profile_switches=self._switches,
            dropped_frames=self._dropped,
            measured_latency_samples=self._inference_count,
            mean_inference_ms=self._inference_total / self._inference_count
            if self._inference_count
            else None,
            profile_counts=dict(self._profiles),
        )
