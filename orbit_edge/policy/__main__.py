import json

from orbit_edge.policy.adaptive import AdaptivePolicy, PolicyConfig, Pressure, Profile
from orbit_edge.policy.metrics import RunManifest, RunMetrics


def main() -> None:
    config = PolicyConfig(
        profiles=(
            Profile(profile_id="low", quality=0.6, calibrated_latency_ms=40),
            Profile(profile_id="medium", quality=0.8, calibrated_latency_ms=70),
            Profile(profile_id="high", quality=0.9, calibrated_latency_ms=100),
        ),
        min_quality=0.75,
    )
    controller = AdaptivePolicy(config, "fixture-camera", leader_epoch=1)
    for mode in ("static", "adaptive"):
        metrics = RunMetrics(
            RunManifest(
                run_id=f"fixture-{mode}",
                revision="fixture-v1",
                mode=mode,
                topology="one camera",
                workload="six CPU observations",
                started_at_ms=0,
                synthetic=True,
            )
        )
        for i, cpu in enumerate((0.95, 0.95, 0.95, 0.48, 0.48, 0.48)):
            stamp = i * 5_000
            sample = Pressure(
                timestamp_ms=stamp, cpu=cpu, queue_depth=0, inference_ms=85
            )
            profile = (
                controller.observe(sample, stamp).profile_id
                if mode == "adaptive"
                else "high"
            )
            metrics.record(profile)
        print(json.dumps(metrics.summary().model_dump(), sort_keys=True))


if __name__ == "__main__":
    main()
