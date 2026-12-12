"""Check the 16-bit display counter, measurement window and recovery criteria."""
import unittest
from probes.report_soak412 import summarize


class SoakTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(seconds=10, milestones=[10], events=[
            dict(type="process_exit", code=0), dict(type="process_exit", code=0)],
            samples=[dict(boot=0, frame=f, frames=n, t=t, hz=441, peak=-40,
                          privateMiB=2300, renderers=2, gen=1)
                     for t,f,n in [(100,65530,0),(5100,7,13),(10100,100,106)]],
            restored=2, **{"pass": True})

    def test_wrap_and_window(self):
        self.data["samples"].extend([dict(boot=0,t=12000),dict(boot=1,t=15000)])
        result,_=summarize(self.data)
        self.assertEqual(result["wraps"],1)
        self.assertEqual(result["milestones"][0]["frames"],106)
        self.assertEqual(result["longestGapMs"],5000)

    def test_stalled_counter(self):
        self.data["samples"][1]["frame"]=65530
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_missing_restart(self):
        self.data["events"].pop()
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_wrong_saved_generation(self):
        self.data["restored"]=1
        with self.assertRaises(ValueError):
            summarize(self.data)
