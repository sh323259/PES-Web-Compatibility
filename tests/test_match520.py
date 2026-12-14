import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from probes.match520 import MatchSession


class IntroTests(unittest.TestCase):
    def test_opt_in_and_bounded_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            session = MatchSession(Path(folder))
            page, image = Mock(), Mock(width=640, height=480)
            image.crop.return_value.getextrema.return_value = [(255, 255)] * 3
            for n in range(20):
                if n == 4:
                    (Path(folder) / "skip-intro").touch()
                session(page, image, n, n * 1000)
            self.assertEqual(session.skips, [6, 14])
            self.assertEqual(page.keyboard.press.call_count, 2)

    def test_transition_cancels_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            session = MatchSession(Path(folder))
            page, image = Mock(), Mock(width=640, height=480)
            (Path(folder) / "skip-intro").touch()
            for n in range(20):
                image.crop.return_value.getextrema.return_value = [(0 if n == 3 else 255, 255)] * 3
                session(page, image, n, n * 1000)
            self.assertEqual(session.skips, [2])
