# CORE-11 — Build notes

Independent profile policy ready for review · owner Vignesh · reviewer Bhavith

Run `python -m pytest -q tests/policy` (4 tests passed on Windows with Python 3.11) and `python -m orbit_edge.policy`. The fixture feeds both policies the same six CPU observations. Static held high for all six. Adaptive spent three observations at high and three at medium, with two profile switches and a quality floor of 0.75. The profile table and workload are synthetic. The manifest reports no measured detector latency.

C11-T01 through C11-T03 cover serialization, downgrade, cooldown, recovery, quality floor, hysteresis, and missing or repeated telemetry. Live detector calibration and quality measurements are pending C02 and INT-04. INT-06 tracks physical comparisons.
