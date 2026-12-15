import unittest

from probes.analyze6105 import totals, validate


class X87Comparison(unittest.TestCase):
    def test_sites_and_precision(self):
        for mode in range(4):
            validate(mode, [[mode, mode & 1, mode & 2, 1, 0, 1]])
        for row in ([1,0,0,1,0,1], [1,2,1,1,0,1], [1,2,0,0,0,1],
                    [1,2,0,1,1,1], [1,2,0,1,0,0], [0,0,0,1,0,1]):
            with self.assertRaises(ValueError):
                validate(1,[row])

    def test_weighting(self):
        data = [dict(ms=100, intervals=1, instructions=20_000_000),
                dict(ms=900, intervals=19, instructions=130_000_000)]
        self.assertEqual(totals(data), dict(fps=20, intervals=20, mips=150, perFrame=7500000))
        with self.assertRaises(ValueError):
            totals([])
