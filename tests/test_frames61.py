import json
from pathlib import Path
import unittest

from probes.analyze61 import pooled, summarize, window


class Frames61Tests(unittest.TestCase):
    def test_rate_uses_elapsed_time_and_strict_thresholds(self):
        result = summarize([100, 110, 160, 260, 420])
        self.assertEqual(result["fps"], 12.5)
        self.assertEqual(result["p50Ms"], 50)
        self.assertEqual(result["over50Ms"], 2)
        self.assertEqual(result["over100Ms"], 1)
        self.assertEqual(result["worstOffsetMs"], 160)

    def test_slow_tail(self):
        times = list(range(100)) + [119, 149]
        result = summarize(times)
        self.assertEqual(result["low1Fps"], 40)
        self.assertEqual(result["p99Ms"], 20)

    def test_boundaries_and_extra_submits(self):
        batches = [
            dict(sample=4, at=10, overflow=False, events=[["present", 1]]),
            dict(sample=8, at=40, overflow=False,
                 events=[["present", 12], ["submit", 14], ["submit", 16], ["present", 32]]),
            dict(sample=12, at=1000, overflow=False, events=[["present", 999]])]
        result = window(batches, 4, 8)
        self.assertEqual(result["present"]["fps"], 50)
        self.assertEqual(result["presentOffsetsMs"], [2, 22])
        self.assertEqual(result["canvasSubmits"], 2)
        with self.assertRaises(ValueError):
            window(batches, 4, 7)
        batches[1]["overflow"] = True
        with self.assertRaises(ValueError):
            window(batches, 4, 8)

    def test_pooled_excludes_wait_and_weights_by_duration(self):
        a = dict(samples=[4, 8], presentOffsetsMs=[10, 20, 30])
        b = dict(samples=[100, 108], presentOffsetsMs=[200, 240])
        result = pooled([a, b])
        self.assertEqual(result["intervals"], 3)
        self.assertEqual(result["fps"], 50)
        self.assertEqual(result["spanMs"], 60)
        with self.assertRaises(ValueError):
            pooled([b, a])

    def test_published_windows(self):
        path = Path(__file__).resolve().parents[1] / "evidence" / "phase61.json"
        data = json.loads(path.read_text(encoding="utf8"))
        for w in data["windows"] + data["references"]:
            self.assertEqual(pooled([w]), w["present"])
        self.assertEqual(pooled(data["windows"]), data["combined"])

    def test_bad_clock(self):
        for times in ([], [1], [1, 1], [1, 3, 2], [0, float("nan")]):
            with self.assertRaises(ValueError):
                summarize(times)
