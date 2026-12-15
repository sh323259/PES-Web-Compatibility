from pathlib import Path
import tempfile
import unittest

from probes.scheduler68 import SchedulerCapture, window


class SchedulerTests(unittest.TestCase):
    def test_counter_window(self):
        first = [5,2**32-1,10,6,0,0,0,0,0,1,90,0,0,16]
        last = [105,99,14,9,0,1,0,0,0,2,95,0,1,16]
        rows = [dict(sample=4,frames=[first,last])]
        r = window(rows,0,4)
        self.assertEqual((r["instructions"],r["timers"],r["switches"]),(100,5,3))
        self.assertEqual((r["forced"],r["urgentNoReady"]),(1,1))
        for index, value in [(10,89),(13,8),(9,None)]:
            rows[0]["frames"][-1]=last.copy()
            rows[0]["frames"][-1][index]=value
            with self.assertRaises(ValueError):
                window(rows,0,4)

    def test_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            capture = SchedulerCapture(folder)
            transform = capture.wrap(None).worker63
            body = transform('v86Inner["tick_hooks_before"] = () => {')
            self.assertIn("spinLoopMissedWaitCount",body)
            Path(folder,"flags").write_text("1")
            with self.assertRaises(ValueError):
                capture.mark(4)
