import csv
import unittest
from types import SimpleNamespace

try:
    import pytest
except ImportError as error:
    raise unittest.SkipTest("pytest is not installed") from error

from experiments.detector_check import match, score, summary


def test_each_labelled_person_is_matched_once():
    person = (0, 0, 10, 20)
    assert match([person, (1, 0, 11, 20)], [person]) == (1, 1, 0)
    assert match([(50, 50, 60, 60)], [person]) == (0, 1, 1)
    assert match([(50, 50, 60, 60)], [person], [(45, 45, 65, 65)]) == (0, 0, 1)
    assert summary(0, 0, 0) == {"correct": 0, "extra": 0, "missed": 0, "precision": None, "recall": None}


def sheet(path, *rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["picture", "people_by_hand", "wrong_boxes", "people_by_yolo"])
        writer.writerows(rows)
    return SimpleNamespace(sheet=path)


def test_hand_counts_become_precision_and_recall(tmp_path):
    result = score(sheet(tmp_path / "a.csv", ["1.jpg", 3, 0, 2], ["2.jpg", 1, 1, 2]))
    assert result["people"] == {"correct": 3, "extra": 1, "missed": 1, "precision": 0.75, "recall": 0.75}


@pytest.mark.parametrize("row", [["1.jpg", "", 0, 2], ["1.jpg", 1, 0, 2], ["1.jpg", 1, 3, 2]])
def test_unfinished_or_impossible_sheets_are_refused(tmp_path, row):
    with pytest.raises(SystemExit):
        score(sheet(tmp_path / "a.csv", row))
