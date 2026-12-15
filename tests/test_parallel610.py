import unittest

from probes.analyze610 import render_window
from probes.parallel610 import instrument


class ParallelTests(unittest.TestCase):
    def test_worker_markers(self):
        before = 'v86Inner["tick_hooks_before"] = () => {}'
        after = 'v86Inner["tick_hooks_after"] = (t) => {}'
        self.assertIn("__end610",instrument(before+after))
        for bad in (before,after,before+after+after):
            with self.assertRaises(ValueError):
                instrument(bad)

    def test_transport_accounting(self):
        a = [5,0,2,1,0,0,0,0,0]
        b = [105,150,6,3,0,0,0,0,0]
        ticks = [dict(sample=4,frames=[a,b])]
        first = dict(mode=True,failed=False,samples=10,batches=12,retiredBatch=10,
                     overlap=7,errors=0,replayMs=5,overlapMs=2,backpressureWaits=0,
                     bytes=100000,swap=dict(batches=0,bytes=0))
        last = dict(first,samples=14,batches=15,retiredBatch=14,overlap=10,
                    replayMs=15,overlapMs=7,bytes=500000,swap=dict(batches=2,bytes=300000))
        def run(r):
            return render_window(ticks,[(0,first),(4,r)],0,4)
        self.assertEqual(run(last)["overlapPct"],50)
        self.assertEqual(run(last)["copyAvoidedPct"],75)
        for bad in [None,dict(last,mode=False),dict(last,errors=1),dict(last,failed=True),
                    dict(last,overlapMs=15),dict(last,samples=15),dict(last,bytes=0)]:
            with self.assertRaises(ValueError):
                run(bad)
