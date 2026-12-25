import json

from orbit_edge.benchmarks.fixture_replay import (
    EXPECTED_BRIGHT_PIXELS,
    fixture,
    infer,
    replay,
)


def test_fixture_ground_truth_matches_unscaled_execution():
    assert infer(fixture(11), stride=1) == EXPECTED_BRIGHT_PIXELS


def test_replay_matches_job_ids_and_keeps_ipc_metrics_separate(tmp_path):
    report = replay(tmp_path, repeats=1, jobs=12)
    assert len(report) == 8
    assert all(row["executed"] + row["not_admitted_by_model"] == 12 for row in report)
    assert all(
        row["ipc_frame_bytes"] == 0 for row in report if row["mode"] == "independent"
    )
    assert all(row["ipc_frame_bytes"] > 0 for row in report if row["mode"] == "central")
    tasks = [
        json.loads(line)
        for line in (tmp_path / "replay-tasks.jsonl").read_text().splitlines()
    ]
    ids = [
        [row["task_id"] for row in tasks if row["run_id"] == f"nominal-4-0-{mode}"]
        for mode in ("independent", "central", "static", "predictive")
    ]
    assert all(item == ids[0] for item in ids)
