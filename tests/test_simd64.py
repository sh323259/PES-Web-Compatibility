import unittest
from pathlib import Path
import json
from probes.cpu63 import transform
from probes.analyze64 import census, controls


class SimdTests(unittest.TestCase):
    def test_isolation(self):
        marker = 'v86Inner["tick_hooks_before"] = () => {'
        self.assertNotIn("shuffle64", transform(marker))
        candidate = transform(marker, shuffle=True)
        self.assertNotIn("setFlagLocals", candidate)
        self.assertNotIn("set_opstats", candidate)
        armed = transform(marker, shuffle=True, census=True)
        for before, after in zip(("pauseEmulator()", "opstats_reset()", "shuffle64_set", "jit_clear_cache_js"),
                                 ("opstats_reset()", "shuffle64_set", "jit_clear_cache_js", "resumeEmulator()")):
            self.assertLess(armed.index(before), armed.index(after))
        with self.assertRaises(ValueError):
            transform(marker, census=True)

    def test_reject_missing_or_mixed(self):
        with self.assertRaises(ValueError):
            controls([], [0])
        for row in (None, {"error": "disabled"},
                    dict(retired=13, counted=12, simd=dict(total=2), shufps=3)):
            with self.assertRaises(ValueError):
                census([[4, row]], 0, 4)

    def test_weighted_totals(self):
        def row(n):
            return dict(counted=n, retired=n+1, simd=dict(total=2), x87=dict(total=1), shufps=1)
        result = census([[4, row(30)], [8, row(70)]], 0, 8)
        self.assertEqual((result["counted"], result["simd"], result["shufps"]), (100, 4, 2))
        with self.assertRaises(ValueError):
            census([[8, row(100)]], 0, 8)

    def test_evidence(self):
        path = Path(__file__).resolve().parents[1] / "evidence/phase64.json"
        data = json.loads(path.read_text())
        self.assertEqual([r["shuffle"] for r in data["controls"]], [0, 1, 1, 0])
        for row in data["controls"]:
            self.assertEqual(row["cumulativeEmits"], 0)
            self.assertAlmostEqual(row["intervals"] * 1000 / row["ms"], row["fps"], places=3)
        self.assertGreater(data["loading"]["shufps"], 0)
        self.assertGreater(data["play"]["counted"], 0)
