import unittest
from collections import Counter

from experiments.review1_walks import plan, score


class WalkEvidence(unittest.TestCase):
    def setUp(self):
        self.rows = plan(17)
        for row in self.rows:
            row["edge"] = {"arrive": "arrived", "stop": "missing", "blind": "unverifiable"}[row["condition"]]
            row["timer"] = "arrived" if row["condition"] == "arrive" else "missing"

    def test_balanced_blank_plan(self):
        rows = plan(17)
        self.assertEqual(rows, plan(17))
        self.assertEqual(Counter(row["condition"] for row in rows), dict(arrive=10, stop=5, blind=5))
        self.assertTrue(all(not row["edge"] and not row["timer"] for row in rows))

    def test_excludes_blind_cases_from_observable_precision(self):
        results = score(self.rows, 17)
        self.assertEqual(results["timer"]["precision_observable"], 1)
        self.assertEqual(results["timer"]["blind_alerts_of_5"], 5)
        self.assertEqual(results["edge"]["blind_abstentions_of_5"], 5)
        self.assertEqual(results["edge"]["blind_alerts_of_5"], 0)

    def test_silence_is_neither_an_arrival_nor_an_abstention(self):
        for row in self.rows:
            row["edge"] = "silent"
        edge = score(self.rows, 17)["edge"]
        self.assertIsNone(edge["precision_observable"])
        self.assertEqual(edge["missed_of_5"], 5)
        self.assertEqual(edge["blind_abstentions_of_5"], 0)
        self.assertEqual(edge["confirmed_arrivals_of_10"], 0)

    def test_rejects_unpaired_or_corrupted_records(self):
        for rows in (plan(17), self.rows[:-1], self.rows[::-1], self.rows * 2,
                     [self.rows[1], *self.rows[1:]], [dict(self.rows[0], timer="unverifiable"), *self.rows[1:]]):
            with self.assertRaises(ValueError):
                score(rows, 17)
