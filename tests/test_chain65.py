import unittest
import tempfile
from pathlib import Path
from probes.analyze65 import dispatch, timing, pooled
from probes.chain65 import COUNTERS, schedule
from probes.cpu63 import transform


class ChainTests(unittest.TestCase):
    def test_isolated_control(self):
        marker = 'v86Inner["tick_hooks_before"] = () => {'
        hook = transform(marker, chain=True)
        self.assertNotIn("setFlagLocals", hook)
        self.assertNotIn("set_dispatch_stats", transform(marker))
        self.assertLess(hook.index("pauseEmulator()"), hook.index("set_dispatch_stats"))
        self.assertLess(hook.index("set_dispatch_stats"), hook.index("resumeEmulator()"))
        with self.assertRaises(ValueError):
            transform(marker, chain=True, shuffle=True)

    def test_no_telemetry_in_timing(self):
        a = [0, 10, 1, 0, 0, 0, 0, 0, 1, 0, 1]
        b = [100, 20, 2, 1, 0, 0, 0, 0, 1, 0, 1]
        ticks = [dict(sample=4, frames=[a, b])]
        self.assertEqual(timing(ticks, 0, 4)["fps"], 10)
        for pair in ([1, 1], [0, 0]):
            b[9:] = pair
            with self.assertRaises(ValueError):
                timing(ticks, 0, 4)

    def test_rates_and_resets(self):
        base = dict.fromkeys(COUNTERS, 10)
        a = dict(base, sample=4, mode=1)
        b = dict(base, sample=8, mode=1, blocks=110, reentry=19,
                 edges=90, chainable=30, dynamicHit=50, dynamicMiss=20)
        stats = dispatch([a,b], 4, 8)
        self.assertEqual(stats["staticSuccessPct"], 80)
        self.assertEqual(stats["dynamicSuccessPct"], 80)
        self.assertEqual(stats["reentriesPerK"], 90)
        for bad in (dict(b, mode=0), dict(b, blocks=1), dict(b, sample=12)):
            with self.assertRaises(ValueError):
                dispatch([a,bad], 4, 8)

    def test_pooled_intervals(self):
        rows = [dict(chain=1, intervals=10, ms=1000), dict(chain=1, intervals=50, ms=3000)]
        self.assertEqual(pooled(rows, 1), 15)
        with self.assertRaises(ValueError):
            pooled(rows, 0)

    def test_schedule(self):
        with tempfile.TemporaryDirectory() as folder:
            control = Path(folder)/"flags"
            seen = []
            for sample in range(4, 128):
                schedule(folder, sample, 4)
                if control.exists():
                    seen.append((sample, control.read_text()))
                    control.unlink()
            self.assertEqual(seen, [(4,"0"), (28,"1"), (52,"1"), (76,"0"),
                                    (100,"reset0"), (120,"reset1")])
