from __future__ import annotations

import pytest

from experiments.core02_field_check import match, pick_indices, summarize_live


def test_picks_are_repeatable_and_spread_over_the_clip() -> None:
    picks = pick_indices(1800, 30, seed=4)
    assert picks == pick_indices(1800, 30, seed=4)
    assert [index // 60 for index in picks] == list(range(30))
    with pytest.raises(ValueError):
        pick_indices(29, 30, seed=4)


def test_second_box_on_one_person_is_false_not_found() -> None:
    person = (0.0, 0.0, 10.0, 20.0)
    found = [(0.6, (0.0, 0.0, 10.0, 19.0)), (0.9, person)]
    assert match([person], found) == {"found": 1, "missed": 0, "false": 1}


def test_poor_overlap_is_both_a_miss_and_a_false_box() -> None:
    assert match([(0, 0, 10, 10)], [(0.9, (8, 8, 18, 18))]) == {
        "found": 0,
        "missed": 1,
        "false": 1,
    }
    assert match([], []) == {"found": 0, "missed": 0, "false": 0}


def sample(at: float, received: int, status: str = "live", **errors: str) -> dict:
    return {
        "at_s": at,
        "memory_mb": 500 + at,
        "status": {
            "inference_ms": 30.0 + at,
            "head_reachable": True,
            "errors": errors,
            "events_dropped": 0,
            "analysed": {"phone-1": received // 10},
            "cameras": {
                "phone-1": {
                    "status": status,
                    "fps": 30.0 if status == "live" else None,
                    "frames_received": received,
                    "frames_skipped": received // 2,
                    "reconnects": int(status != "live"),
                }
            },
        },
    }


def test_live_summary_counts_from_the_first_live_sample() -> None:
    samples = [
        sample(0, 100),
        sample(5, 200, "reconnecting", **{"phone-1": "RuntimeError"}),
        sample(10, 400),
    ]
    result = summarize_live(samples, "phone-1")
    assert result["runtime_s"] == 10
    assert result["frames_received"] == 300
    assert result["frames_analysed"] == 30
    assert result["camera_fps_overall"] == 30
    assert result["samples_camera_not_live"] == 1
    assert result["errors_seen"] == ["phone-1: RuntimeError"]
    with pytest.raises(ValueError):
        summarize_live(samples[:1], "phone-1")
