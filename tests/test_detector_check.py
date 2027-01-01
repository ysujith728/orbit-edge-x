import unittest

from experiments.detector_check import match, summary


class DetectorCheck(unittest.TestCase):
    def test_each_labelled_person_is_matched_once(self):
        person = (0, 0, 10, 20)
        assert match([person, (1, 0, 11, 20)], [person]) == (1, 1, 0)
        assert match([(50, 50, 60, 60)], [person]) == (0, 1, 1)
        assert match([(50, 50, 60, 60)], [person], [(45, 45, 65, 65)]) == (0, 0, 1)
        assert summary(0, 0, 0) == {"correct": 0, "extra": 0, "missed": 0, "precision": None, "recall": None}
