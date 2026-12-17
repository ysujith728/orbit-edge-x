import pytest

from src.resource_management.resource_score import (
    ResourceScoreWeights,
    calculate_resource_score,
)


@pytest.mark.parametrize(
    ("cpu", "memory", "expected"),
    [
        (0, 0, 1),
        (100, 100, 0),
        (25, 50, 0.65),
        (None, 50, 0.2),
        (0, None, 0.6),
        (None, None, 0),
        (float("nan"), 0, 0.4),
        (101, -1, 0),
    ],
)
def test_score_bounds_and_missing_readings(cpu, memory, expected):
    score = calculate_resource_score(cpu, memory)
    assert 0 <= score <= 1
    assert score == pytest.approx(expected)


def test_custom_weights():
    assert calculate_resource_score(0, 100, ResourceScoreWeights(1, 3)) == 0.25
    assert calculate_resource_score(100, 0, ResourceScoreWeights(0, 1)) == 1


@pytest.mark.parametrize(
    ("cpu", "memory"), [(0, 0), (-1, 1), (1, float("inf")), (float("nan"), 1)]
)
def test_invalid_weights_are_rejected(cpu, memory):
    with pytest.raises(ValueError):
        ResourceScoreWeights(cpu, memory)
