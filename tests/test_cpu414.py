"""Regression checks for the CPU experiment without a browser."""
import unittest
from pathlib import Path
from probes.report_cpu414 import PLAN, cpu_cost, summarize, validate


class Cpu414Tests(unittest.TestCase):
    def test_cpu_per_frame(self):
        rows = [dict(boot=0, rendererIds=[1, 3], rendererCPU=2.0, frames=4),
                dict(boot=0, rendererIds=[1, 3], rendererCPU=2.5, frames=104),
                dict(boot=1, rendererIds=[8], rendererCPU=0, frames=0)]
        self.assertEqual(cpu_cost(rows), 5)
        rows[1]["rendererIds"] = [1, 4]
        self.assertIsNone(cpu_cost(rows))
        self.assertIsNone(cpu_cost([]))

    def test_wrong_jit(self):
        row = dict(bundle="paced414-7", mask=7, seconds=10, flags=True, jitChecks=[1,1,1,0])
        with self.assertRaisesRegex(ValueError, "JIT"):
            validate(row, ("paced414-7", True))

    def test_matrix(self):
        for k in (0,300,750,1500):
            for ms in (1,16):
                self.assertIn((f"cpu414-{k}-{ms}",False),PLAN)
        for name in ("load413-7","paced414-7"):
            for flags in (True,False):
                self.assertEqual(PLAN.count((name,flags)),2)
        with self.assertRaises(ValueError):
            summarize([])

    def test_integer_reference(self):
        code = (Path(__file__).resolve().parents[1]/"probes/load413.h").read_text()
        x = 1
        for step in range(1,300001):
            x = (x ^ (x << 13)) & 0xffffffff
            x ^= x >> 17
            x = (x ^ (x << 5)) & 0xffffffff
            if step in (150000,300000):
                self.assertIn(f"cpuBatch413({step},0x{x:08x}u)",code)
