import json
from pathlib import Path
import unittest

from probes.analyze63 import measure
from probes.sample62 import classify
from probes.cpu63 import classify63, transform


class Cpu63Tests(unittest.TestCase):
    def test_core_wasm_is_not_javascript(self):
        frames = [
            ("http://localhost/v86.wasm?t=123", "cycle_internal"),
            ("wasm://wasm/abc", "g12345678@t99"),
            ("wasm://wasm/def", "unidentified"),
            ("http://localhost/v86.js", "main_loop"),
        ]
        result = classify63(dict(startTime=0, endTime=5000, samples=[0,0,1,2,3],
                                 nodes=[dict(id=i, callFrame=dict(url=u, functionName=f))
                                        for i,(u,f) in enumerate(frames)]))
        self.assertEqual(result["hits"], dict(coreWasm=2, jit=1, otherWasm=1, v86Script=1))
        self.assertNotIn("g12345678", str(result))

    def test_legacy_meter_recognizes_wasm_url(self):
        result = classify(dict(samples=[2], startTime=0, endTime=1000, nodes=[
            dict(id=2, callFrame=dict(url="http://localhost/v86.wasm?t=1", functionName="cycle_internal"))]))
        self.assertEqual(result["hits"], {"wasm": 1})

    def test_wrap_and_config(self):
        a = [10, 2**32-3, 8, 5, 0, 0, 0, 0, 1]
        b = [110, 7, 10, 6, 0, 0, 0, 0, 1]
        batches = [dict(sample=4, frames=[a,b])]
        result = measure(batches, 0, 4)
        self.assertEqual(result["instructions"], 10)
        self.assertEqual(result["perTick"], 5)
        self.assertEqual(result["switches"], 1)
        self.assertEqual(result["fps"], 10)
        b[-1] = 0
        with self.assertRaises(ValueError):
            measure(batches, 0, 4)

    def test_recorded_controls(self):
        data = json.loads((Path(__file__).resolve().parents[1] / "evidence" / "phase63.json").read_text())
        runs = data["baseline"]["controls"]
        self.assertEqual([r["flags"] for r in runs], [0, 1, 1, 0])
        for i in (0, 1):
            selected = [r for r in runs if r["flags"] == i]
            fps = 1000*sum(r["intervals"] for r in selected)/sum(r["ms"] for r in selected)
            self.assertAlmostEqual(fps, data["baseline"]["pooledFps"][i], places=3)
        for key in ("baseline", "verification"):
            cpu = data[key]["cpu"]
            self.assertEqual(sum(cpu["counts"].values()), cpu["total"])
            for name, count in cpu["counts"].items():
                self.assertEqual(sum(s["hits"].get(name, 0) for s in cpu["sessions"]), count)
        self.assertEqual([w["action"] for w in data["verification"]["windows"]],
                         ["kept", "reset", "reset", "kept", "reset", "kept", "reset", "reset"])

    def test_missing_markers(self):
        with self.assertRaises(ValueError):
            transform("unexpected")
        with self.assertRaises(ValueError):
            measure([], 4, 8)
