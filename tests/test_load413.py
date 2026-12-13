"""Measurement checks independent of Edge, Zig and BottleShip."""
import unittest
from probes.report_load413 import compare, measure, PLAN


def trial(mask=0, seconds=30):
    writes=seconds//10
    rows=[]
    for i in range(writes+1):
        rows.extend([
            dict(boot=0, t=i*10000, pressed=True, frames=500*i,
                 gen=i+1, hz=441,peak=-40,gridHash=i),
            dict(boot=0, t=i*10000+100, pressed=False, frames=500*i+5,
                 gen=i+1, hz=441,peak=-40,gridHash=i,privateMiB=2350+i)])
    rows.extend([dict(boot=1,gen=writes+1,hz=441,peak=-40,pressed=False),
                 dict(boot=1,gen=writes+2,hz=441,peak=-40,pressed=True)])
    return {"mask":mask,"seconds":seconds,"edge":"test","samples":rows,"rate":50,
            "events":[dict(type="process_exit",boot=i,code=0,crashed=False) for i in range(2)],
            "pass":True,"restored":writes+1}


class LoadComparisonTests(unittest.TestCase):
    def test_rate_and_logical_bytes(self):
        self.assertEqual(measure(trial(4))["logicalMiB"],3000)
        self.assertEqual(measure(trial())["logicalMiB"],0)

    def test_stale_restore(self):
        row=trial()
        row["samples"][-2]["gen"]=1
        with self.assertRaises(ValueError):
            measure(row)

    def test_static_geometry(self):
        row=trial(1)
        for s in row["samples"]:
            s["gridHash"]=4
        with self.assertRaises(ValueError):
            measure(row)

    def test_recomputed_rate(self):
        row=trial()
        row["rate"]=60
        with self.assertRaises(ValueError):
            measure(row)

    def test_pairing(self):
        rows=[trial(mask,seconds) for seconds,mask in PLAN]
        self.assertEqual(compare(rows)["groups"][-1]["deltaPct"],0)
        rows[1]["edge"]="changed"
        with self.assertRaises(ValueError):
            compare(rows)
