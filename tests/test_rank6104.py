import unittest
from unittest.mock import patch

from probes import analyze6104 as analysis


def row(n):
    table = [dict(name="register", n=n)]
    return dict(counted=n, retired=200, classes=table, groups=table,
                memory=dict(ops=0, forms=[]))


class Ranks(unittest.TestCase):
    def test_inactive_entries(self):
        rows = dict(leaders=[[4, dict(hits=dict(generated=100)), [10]*10]],
                    ranks=[[16, [row(100), row(5)] + [row(0)]*9]])
        with patch.object(analysis, "read", lambda _, name: rows[name]):
            ranks = analysis.ranked(None, 4, 16)["leaders"]
            self.assertEqual(ranks[0]["instructionPct"], 5)
            self.assertEqual(ranks[0]["samplePct"], 10)
            self.assertEqual(ranks[1]["activeIntervals"], 0)
            rows["ranks"][0][1][1] = row(110)
            with self.assertRaises(ValueError):
                analysis.ranked(None, 4, 16)

    def test_incomplete_or_counted_timing(self):
        with self.assertRaises(ValueError):
            analysis.select([(4,1), (12,1)], 0, 12)
        with patch.object(analysis, "read", return_value=[(n,[1,0,0,1]) for n in (8,12,16)]):
            with self.assertRaises(ValueError):
                analysis.timing(None, 0, 10, [0])

    def test_weighted_totals(self):
        rows = [dict(value=0, intervals=2, ms=100, instructions=300),
                dict(value=0, intervals=8, ms=900, instructions=700),
                dict(value=1, intervals=20, ms=1000, instructions=2500)]
        totals = analysis.compare(rows)
        self.assertEqual(totals["0"]["fps"], 10)
        self.assertEqual(totals["1"]["perFrame"], 125)
        with self.assertRaises(ValueError):
            analysis.compare(rows[:2])
