import csv
import json

from orbit_edge.benchmarks.__main__ import report
from orbit_edge.benchmarks.placement_trial import MODES, run_trial, workload


def test_matched_inputs_and_no_placements_to_unavailable_node():
    jobs = workload(1, 60, 2)
    assert jobs == workload(1, 60, 2)
    for mode in MODES:
        outcomes = run_trial(jobs, 2, mode, "worker-outage")
        assert [row.task_id for row in outcomes] == [str(job.task_id) for job in jobs]
        assert all(row.chosen_node != "worker-0" for row in outcomes[20:30])
        assert all(
            row.modeled_completion_ms is None or row.modeled_completion_ms <= 650
            for row in outcomes
        )
    independent = run_trial(jobs, 2, "independent", "nominal")
    assert all(row.modeled_payload_bytes == 0 for row in independent)


def test_export_manifest_raw_outcomes_and_summaries(tmp_path):
    summaries = report(tmp_path, repetitions=2, count=20, worker_sizes=[1, 2])
    assert len(summaries) == 32
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["synthetic"]
    with (tmp_path / "runs.csv").open(newline="") as stream:
        records = list(csv.DictReader(stream))
    samples = [
        json.loads(line) for line in (tmp_path / "tasks.jsonl").read_text().splitlines()
    ]
    assert len(samples) == 32 * 20
    assert {row["run_id"] for row in records} == {row["run_id"] for row in samples}
    assert all(
        int(row["completed"]) + int(row["missed"]) == int(row["offered"])
        for row in records
    )
