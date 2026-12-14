import json
from pathlib import Path
import unittest

from probes.analyze62 import intervals, summary, select
from probes.sample62 import classify


class MeterTests(unittest.TestCase):
    def test_cpu_leaves_not_node_hit_count(self):
        profile = dict(startTime=0, endTime=4000, samples=[1, 1, 1, 2], nodes=[
            dict(id=1, hitCount=2, callFrame=dict(functionName="f", url="wasm://example")),
            dict(id=2, hitCount=0, callFrame=dict(functionName="g", url="/src/worker/core/test.ts?x"))
        ])
        result = classify(profile)
        self.assertEqual(result["hits"], {"wasm": 3, "workerJS": 1})
        self.assertEqual(result["topModules"], [("core/test.ts", 1)])
        profile["samples"].append(3)
        with self.assertRaises(ValueError):
            classify(profile)

    def test_no_double_count_of_gpu_or_requested_sleep(self):
        frames = [[0]*13+[3], [100, 80, 5, 2, 30, 22, 1, 3, 6, 300, 0, 4, 8, None]]
        row = summary(list(intervals(frames)))
        self.assertEqual(row["fps"], 10)
        self.assertEqual(row["tickRest"], 70)
        self.assertEqual(row["residual"], 13)
        self.assertEqual(row["fenceDist"]["p95"], 3)

    def test_evidence(self):
        path = Path(__file__).resolve().parents[1] / "evidence" / "phase62.json"
        data = json.loads(path.read_text(encoding="utf8"))
        for game in ("gameA", "gameB"):
            row = data[game]
            self.assertEqual(row["all"]["intervals"], row["slow"]["intervals"] + row["fast"]["intervals"])
            stats = row["all"]
            self.assertAlmostEqual(stats["ms"], sum(stats[k] for k in ("tick", "gdi", "message", "residual")), places=3)
        self.assertEqual(sum(data["workerHits"].values()), data["totalHits"])
        for k, n in data["workerHits"].items():
            self.assertEqual(sum(p["hits"].get(k, 0) for p in data["profiles"]), n)

    def test_bad_boundaries(self):
        with self.assertRaises(ValueError):
            list(intervals([[0]*14, [1, 9]+[0]*12]))
        with self.assertRaises(ValueError):
            select([], (4, 12))
