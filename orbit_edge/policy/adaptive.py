"""Per-camera hysteresis with a calibrated minimum quality."""

from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from orbit_edge.handover.models import Identifier, Timestamp, Version

Ratio = Annotated[float, Field(strict=True, ge=0, le=1)]
Millis = Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]
Positive = Annotated[int, Field(strict=True, gt=0)]


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True)


class Profile(Contract):
    profile_id: Identifier
    quality: Ratio
    calibrated_latency_ms: Millis


class PolicyConfig(Contract):
    profiles: tuple[Profile, ...] = Field(min_length=1, max_length=3)
    min_quality: Ratio
    cpu_low: Ratio = 0.55
    cpu_high: Ratio = 0.85
    queue_low: Timestamp = 1
    queue_high: Positive = 6
    latency_budget_ms: Positive = 150
    consecutive: Positive = 3
    cooldown_ms: Timestamp = 10_000
    max_sample_age_ms: Positive = 6_000
    ttl_ms: Positive = 15_000

    @model_validator(mode="after")
    def usable_configuration(self):
        quality = [profile.quality for profile in self.profiles]
        latency = [profile.calibrated_latency_ms for profile in self.profiles]
        if quality != sorted(set(quality)) or latency != sorted(latency):
            raise ValueError("profiles must ascend by quality and latency")
        if len({profile.profile_id for profile in self.profiles}) != len(self.profiles):
            raise ValueError("profile IDs must be unique")
        if quality[-1] < self.min_quality:
            raise ValueError("no profile meets minimum quality")
        if self.cpu_low >= self.cpu_high or self.queue_low >= self.queue_high:
            raise ValueError("recovery thresholds must be below overload thresholds")
        return self


class Pressure(Contract):
    timestamp_ms: Timestamp
    cpu: Ratio | None
    queue_depth: Timestamp | None
    inference_ms: Millis | None


class ProfilePolicy(Contract):
    schema_version: Version = 1
    policy_id: UUID
    camera_id: Identifier
    profile_id: Identifier
    min_quality: Ratio
    expires_at_ms: Timestamp
    leader_epoch: Timestamp
    reason: str


class AdaptivePolicy:
    """Call once per observation for a single camera."""

    def __init__(self, config: PolicyConfig, camera_id: str, leader_epoch: int):
        self.config = config
        self.camera_id = camera_id
        self.leader_epoch = leader_epoch
        self._allowed = tuple(
            p for p in config.profiles if p.quality >= config.min_quality
        )
        self._current = len(self._allowed) - 1
        self._last_sample = -1
        self._last_switch = -config.cooldown_ms
        self._streak = 0
        self._direction = 0

    def observe(self, sample: Pressure, now_ms: int) -> ProfilePolicy:
        reason = self._update(sample, now_ms)
        return ProfilePolicy(
            policy_id=uuid4(),
            camera_id=self.camera_id,
            profile_id=self._allowed[self._current].profile_id,
            min_quality=self.config.min_quality,
            expires_at_ms=now_ms + self.config.ttl_ms,
            leader_epoch=self.leader_epoch,
            reason=reason,
        )

    def _update(self, sample: Pressure, now: int) -> str:
        config = self.config
        if not 0 <= now - sample.timestamp_ms <= config.max_sample_age_ms:
            self._streak = 0
            return "stale_telemetry"
        if sample.timestamp_ms <= self._last_sample:
            return "repeated_telemetry"
        self._last_sample = sample.timestamp_ms
        if (
            sample.cpu is None
            or sample.queue_depth is None
            or sample.inference_ms is None
        ):
            self._streak = 0
            return "missing_telemetry"

        overloaded = (
            sample.cpu >= config.cpu_high
            or sample.queue_depth >= config.queue_high
            or sample.inference_ms >= config.latency_budget_ms
        )
        recovered = (
            sample.cpu <= config.cpu_low
            and sample.queue_depth <= config.queue_low
            and sample.inference_ms <= 0.8 * config.latency_budget_ms
        )
        direction = -1 if overloaded else 1 if recovered else 0
        if direction != self._direction or not direction:
            self._streak = 0
            self._direction = direction
        if not direction:
            return "within_hysteresis_band"

        self._streak = min(self._streak + 1, config.consecutive)
        if self._streak < config.consecutive:
            return "awaiting_consecutive_observations"
        target = self._current + direction
        if target < 0:
            return "quality_floor"
        if target >= len(self._allowed):
            return "highest_profile"
        if now - self._last_switch < config.cooldown_ms:
            return "cooldown"
        if (
            direction > 0
            and self._allowed[target].calibrated_latency_ms > config.latency_budget_ms
        ):
            return "target_exceeds_latency_budget"
        self._current = target
        self._streak = 0
        self._last_switch = now
        return "overload_downgrade" if direction < 0 else "recovered_upgrade"
