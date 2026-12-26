import pytest
from pydantic import ValidationError

from orbit_edge.policy.adaptive import (
    AdaptivePolicy,
    PolicyConfig,
    Pressure,
    Profile,
    ProfilePolicy,
)
from orbit_edge.policy.metrics import RunManifest, RunMetrics


def profile(profile_id, quality, latency):
    return Profile(
        profile_id=profile_id, quality=quality, calibrated_latency_ms=latency
    )


def observe(controller, stamp, cpu, queue=0, delay=70):
    sample = Pressure(
        timestamp_ms=stamp, cpu=cpu, queue_depth=queue, inference_ms=delay
    )
    return controller.observe(sample, stamp)


def test_downgrade_floor_and_recovery_follow_streak_and_cooldown():
    config = PolicyConfig(
        profiles=(
            profile("low", 0.6, 40),
            profile("medium", 0.8, 70),
            profile("high", 0.9, 100),
        ),
        min_quality=0.75,
        consecutive=2,
        cooldown_ms=10_000,
    )
    controller = AdaptivePolicy(config, "camera-a", 2)
    assert observe(controller, 0, 0.95).profile_id == "high"
    down = observe(controller, 1_000, 0.95)
    assert down.reason == "overload_downgrade" and down.profile_id == "medium"
    assert ProfilePolicy.model_validate_json(down.model_dump_json()) == down
    observe(controller, 2_000, 0.95)
    assert observe(controller, 3_000, 0.95).reason == "quality_floor"
    observe(controller, 4_000, 0.4)
    assert observe(controller, 5_000, 0.4).reason == "cooldown"
    assert observe(controller, 12_000, 0.4).profile_id == "high"


def test_stable_band_and_missing_telemetry_prevent_switch():
    config = PolicyConfig(
        profiles=(profile("low", 0.7, 40), profile("high", 0.9, 100)),
        min_quality=0.6,
        consecutive=2,
    )
    controller = AdaptivePolicy(config, "camera-a", 1)
    observe(controller, 0, 0.95)
    assert observe(controller, 1_000, None).reason == "missing_telemetry"
    assert observe(controller, 2_000, 0.95).profile_id == "high"
    assert observe(controller, 2_000, 0.95).reason == "repeated_telemetry"
    assert observe(controller, 3_000, 0.7).reason == "within_hysteresis_band"
    assert observe(controller, 4_000, 0.95).profile_id == "high"


def test_invalid_profile_table():
    with pytest.raises(ValidationError):
        PolicyConfig(
            profiles=(profile("high", 0.9, 100), profile("low", 0.7, 40)),
            min_quality=0.6,
        )
    with pytest.raises(ValidationError):
        PolicyConfig(profiles=(profile("low", 0.7, 40),), min_quality=0.8)


def test_run_summary_preserves_mode_and_unavailable_latency():
    manifest = RunManifest(
        run_id="trial-1",
        revision="revision",
        mode="adaptive",
        topology="fixture",
        workload="test",
        synthetic=True,
        started_at_ms=0,
    )
    metrics = RunMetrics(manifest)
    metrics.record("high")
    assert metrics.summary().mean_inference_ms is None
    metrics.record("medium", dropped_frames=2, inference_ms=10)
    result = metrics.summary()
    assert result.profile_switches == 1
    assert result.measured_latency_samples == 1
    assert result.dropped_frames == 2
    assert result.mean_inference_ms == 10
