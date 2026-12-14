from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from probes import saves517 as saves


class SaveTests(unittest.TestCase):
    def test_reject_unsafe_or_duplicate_names(self):
        for names in [["../a.bin"], ["a.bin", "A.BIN"], ["file.exe"], ["a/b.bin"]]:
            with self.assertRaises(ValueError):
                saves.validate([[name, "YQ=="] for name in names])

    def test_reject_invalid_payload(self):
        for data in ["", "!", "YWJj"]:
            with patch.object(saves, "LIMIT", 2), self.assertRaises(ValueError):
                saves.validate([["file.bin", data]])

    def test_roundtrip_and_empty_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "save.json"
            rows = [["A.bin", "YQ=="], ["B.bin", "Yg=="]]
            page = Mock()
            page.evaluate.side_effect = [rows, [], None, rows[::-1], None, []]
            self.assertEqual(saves.restore(page, path), 0)
            self.assertEqual(saves.snapshot(page, path), 2)
            self.assertEqual(saves.snapshot(page, path), 0)
            self.assertEqual(saves.restore(page, path), 2)
            with self.assertRaises(ValueError):
                saves.restore(page, path)
