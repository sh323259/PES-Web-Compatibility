import unittest
from probes.report_loader421 import compare


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.runs = [dict(name="sample-421", trial=i, expected=1410, outcome="nonzero_exit",
                          events=[dict(stage="process_exit", code=1410)], **{"pass": True})
                     for i in (1, 2)]

    def check_pair(self):
        return compare(self.runs, "sample", [1410, 1410])[1]

    def test_match(self):
        self.assertEqual(self.check_pair(), "일치")

    def test_missing_detach(self):
        for r in self.runs:
            r["events"][0]["code"] = 110
        self.assertEqual(self.check_pair(), "초기화·해제 순서 불일치")

    def test_crash(self):
        self.runs[0]["events"][0]["crashed"] = True
        self.assertEqual(self.check_pair(), "반복 결과 불일치")

    def test_duplicate(self):
        self.runs[0]["trial"] = 2
        with self.assertRaises(ValueError):
            self.check_pair()
