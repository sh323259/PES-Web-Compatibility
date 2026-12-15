import unittest
from probes.analyze6101 import inside,stats


class HardwareTests(unittest.TestCase):
    def test_complete_intervals_only(self):
        rows = [dict(at=i*1000) for i in range(9)]
        self.assertEqual(inside(rows,500,4800),rows[2:5])
        with self.assertRaises(ValueError):
            inside(rows,500,3000)
        with self.assertRaises(ValueError):
            inside(rows[:3]+rows[6:],0,8000)

    def test_empty_and_percentile(self):
        with self.assertRaises(ValueError):
            stats([])
        self.assertEqual(stats(range(1,21)),dict(min=1,max=20,avg=10.5,p95=19))
