import json
import unittest

from probes.analyze6103 import hot, mix


class HotTests(unittest.TestCase):
    def test_entry_not_slot_or_node(self):
        names = ["g1234@t1", "g1234@t7", "g4321@t1", "unknown"]
        nodes = [dict(id=i, callFrame=dict(url="wasm://x", functionName=name))
                 for i, name in enumerate(names)]
        profile = dict(nodes=nodes, samples=[0, 1, 2, 3], startTime=0, endTime=4000)
        out = hot([profile, profile])
        self.assertEqual(out["distinct"], 2)
        self.assertEqual(out["topTenHits"], [[2, 2], [1, 1]])
        self.assertEqual(out["halfEntries"], 1)
        self.assertNotIn("1234", json.dumps(out))

    def test_weighted_mix(self):
        def row(n):
            table = [dict(name="sample", n=n)]
            return dict(classes=table, groups=table, counted=n, retired=10,
                        memory=dict(ops=n, forms=table))
        result = mix([row(2), row(9)])
        self.assertEqual(result["coveragePct"], 55)
        self.assertTrue(result["addressingMatches"])
        with self.assertRaises(ValueError):
            mix([dict(row(9), classes=[])])
        with self.assertRaises(ValueError):
            mix([dict(error="unwarmed")])
