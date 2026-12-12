"""Synthetic tests for RAM sample acceptance and comparison windows."""
import unittest

from probes.summarize_memory import summarize


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.data = {"profile": 1024, "cycles": 4, "samples": []}
        for i, value in enumerate([2000, 1990, 2004, 2100, 1700], 1):
            checks = ["ok"] * 10
            if i > 1:
                checks[7] = "saved"
            self.data["samples"].append(dict(mode="large" if i <= 4 else "coast",
                iteration=i, presents=2, checks=checks, sha256="example",
                memory={"wasm": {"guestRamMB": 1024}},
                active={"privateMiB": value}, closed={"privateMiB": i}))

    def test_equal_windows(self):
        result = summarize(1024, self.data)
        self.assertEqual(result["activeMiB"], 2000)
        self.assertEqual(result["allClosedRangeMiB"], [1, 4])

    def test_wrong_guest_size(self):
        self.data["samples"][0]["memory"]["wasm"]["guestRamMB"] = 1536
        with self.assertRaises(ValueError):
            summarize(1024, self.data)

    def test_lost_save_outside_comparison_window(self):
        self.data["samples"][3]["checks"][7] = "ok"
        with self.assertRaises(ValueError):
            summarize(1024, self.data)
