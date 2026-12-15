import unittest
from probes.analyze66 import timing, counters
from probes.cpu63 import transform


class LocalityTests(unittest.TestCase):
    def test_isolation(self):
        marker = 'v86Inner["tick_hooks_before"] = () => {'
        self.assertNotIn("__slot66", transform(marker))
        hook = transform(marker, locality=True)
        self.assertLess(hook.index("pauseEmulator()"), hook.index("set_jit_config(10"))
        self.assertLess(hook.index("jit_clear_cache_js()"), hook.index("resumeEmulator()"))
        with self.assertRaises(ValueError):
            transform(marker, locality=True, chain=True)

    def test_independent_windows(self):
        a = [0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1]
        b = [100, 1000, 3, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1]
        batches = [dict(sample=4, frames=[a,b])]
        self.assertEqual(timing(batches,10,0,4)["enabled"],0)
        self.assertEqual(timing(batches,11,0,4)["enabled"],1)
        for index in (8,9,10,11,12):
            b[index] ^= 1
            for slot in (10,11):
                with self.assertRaises(ValueError):
                    timing(batches,slot,0,4)
            b[index] ^= 1

    def test_counter_deltas(self):
        a = [4,1,1,100,1,1,1,1,1]
        b = [8,1,1,200,10,2,3,4,2]
        r = counters([a,b],4,8)
        self.assertEqual(r["x87"]["hitPct"],90)
        self.assertEqual(r["push"]["hitPct"],75)
        for i in (0,1,2,3,4,5,6,7,8):
            bad = b.copy()
            bad[i] = 0
            with self.assertRaises(ValueError):
                counters([a,bad],4,8)
