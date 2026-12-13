"""Synthetic regression checks for Phase 4.27 report validation."""
import json
import tempfile
import time
import unittest
from pathlib import Path

from probes.report_preflight427 import summarize


class PreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name, n in (("api419", 5), ("diag49", 4), ("loader420/browser", 14),
                        ("loader421/browser", 18), ("lifetime423/browser", 6),
                        ("tls410/browser", 4), ("thread4101/browser", 10), ("phase411/report", 2)):
            self.write(name, {"pass": True, "runs": [{"pass": True}] * n})
        for name in ("compat47", "init48"):
            self.write(name, {"checks": ["ok"] * 10})
        for name, flags in (("integrity", "0001100"), ("overlay", "000100"),
                            ("overlay-default", "000100"), ("browser", "00"), ("default", "00")):
            cycles = [{"load": {"kind": "restored", "overlayChanged": bit == "1"}} for bit in flags]
            self.write("snapshot424/" + name, {"cycles": cycles, "pass": True})

    def write(self, name, obj):
        path = self.root / (name + ".json")
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(obj), encoding="utf-8")

    def test_summary(self):
        summary = summarize(self.root, 0)
        self.assertEqual(sum(summary["syntheticRuns"].values()), 63)
        self.assertEqual(sum(summary["browserRestores"].values()), 23)
        self.assertFalse(summary["gameExecuted"])

    def test_reject_stale(self):
        with self.assertRaisesRegex(ValueError, "Stale"):
            summarize(self.root, time.time() + 600)

    def test_reject_incomplete(self):
        self.write("api419", {"runs": []})
        with self.assertRaisesRegex(ValueError, "api419"):
            summarize(self.root, 0)

    def test_reject_unexpected_warning(self):
        load = {"kind": "restored", "overlayChanged": True}
        self.write("snapshot424/browser", {"cycles": [{"load": load}] * 2, "pass": True})
        with self.assertRaisesRegex(ValueError, "browser"):
            summarize(self.root, 0)
