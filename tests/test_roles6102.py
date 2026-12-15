import unittest
from probes.analyze6102 import classify, delta, wasm_cost


class RolesTests(unittest.TestCase):
    def test_exclusive_leaf_counts(self):
        names = [("wasm://a", "g123@t4"), ("wasm://b", "unknown"),
                 ("/v86.wasm?a", "14cycle_internal"),
                 ("/v86.wasm", "jit_find_cache_entry_for_dynamic_chaining"),
                 ("", "(idle)")]
        nodes = [dict(id=i, callFrame=dict(url=u, functionName=n)) for i, (u, n) in enumerate(names)]
        p = classify(dict(startTime=0, endTime=6000, nodes=nodes, samples=[0, 1, 2, 3, 4, 0]))
        self.assertEqual(p["hits"], dict(generated=2, otherWasm=1, cycleInternal=1,
                                          dynamicLookup=1, idle=1))
        self.assertEqual(p["samples"], 6)

    def test_trace_thread_time(self):
        k = "wasm.CompileLazy"
        rows = [(k, 2, 1, "X", 8000, 300), (k, 2, 1, "X", 5000, None),
                (k, 4, 1, "X", 2000, 150), (k, 2, 8, "X", 100, 100),
                (k, 2, 1, "I", 700, 600)]
        self.assertEqual(wasm_cost(rows, 1, 2)[k],
                         dict(count=3, timed=2, threads=2, emulatorCpuMs=.3, otherCpuMs=.15))

    def test_async_boundary_and_reset(self):
        rows = [(0, dict(submitted=1, resolved=0)), (4, dict(submitted=1, resolved=1))]
        self.assertEqual(delta(rows, 0, 4), dict(submitted=0, resolved=1))
        with self.assertRaises(ValueError):
            delta(rows, 4, 0)
