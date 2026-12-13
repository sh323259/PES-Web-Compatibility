import io
from pathlib import Path
import tempfile
import unittest
import zipfile

from probes.folder50 import FolderView


class FolderViewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.exe = self.root / "Example.exe"
        self.exe.write_bytes(b"synthetic")
        (self.root / "한글.txt").write_bytes(b"")
        self.view = FolderView(self.root, "example.exe")

    def test_range_and_index(self):
        data = self.view.span(0, self.view.size)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(z.getinfo("rom/한글.txt").file_size, 0)
            self.assertEqual(z.getinfo("rom/Example.exe").file_size, 9)
        pos = data.index(b"synthetic")
        self.assertEqual(self.view.span(pos+1, pos+4), b"ynt")
        self.assertEqual(self.view.span(pos-4, pos+12), data[pos-4:pos+12])

    def test_invalid_range(self):
        for bounds in [(-1, 2), (2, 2), (0, self.view.size+1)]:
            with self.assertRaises(ValueError):
                self.view.span(*bounds)

    def test_change_rejected(self):
        self.exe.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.view.span(0, self.view.size)

    def test_escape(self):
        with self.assertRaises(ValueError):
            FolderView(self.root, "../Example.exe")
