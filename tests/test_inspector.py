"""Synthetic test fixtures only: no game files or third-party binaries."""
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
from inspect_installation import PEError, inspect_pe, inspect_installation  # noqa: E402


def fake_pe32() -> bytes:
    data = bytearray(0x600)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, 0x84, 0x14C, 1, 0, 0, 0, 224, 2)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x10B)
    struct.pack_into("<I", data, opt + 60, 0x200)
    struct.pack_into("<I", data, opt + 92, 16)
    struct.pack_into("<II", data, opt + 104, 0x1000, 60)
    section = opt + 224
    data[section:section+8] = b".idata\0\0"
    struct.pack_into("<IIII", data, section + 8, 0x400, 0x1000, 0x400, 0x200)
    struct.pack_into("<I", data, 0x200 + 12, 0x1080)
    struct.pack_into("<I", data, 0x214 + 12, 0x1090)
    data[0x280:0x289] = b"d3d9.dll\0"
    data[0x290:0x29D] = b"kernel32.dll\0"
    return bytes(data)


class InspectorTests(unittest.TestCase):
    def test_parse_pe32(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "fixture.exe"
            target.write_bytes(fake_pe32())
            result = inspect_pe(target)
            self.assertEqual(result["architecture"], "x86")
            self.assertEqual(result["format"], "PE32")
            self.assertEqual(result["graphics_imports"], ["d3d9.dll"])
            self.assertEqual(result["imports"], ["d3d9.dll", "kernel32.dll"])

    def test_truncated_pe(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "broken.exe"
            target.write_bytes(b"MZ")
            with self.assertRaises(PEError):
                inspect_pe(target)

    def test_inventory_and_original_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = fake_pe32()
            (root / "fixture.exe").write_bytes(original)
            (root / "kitserver").mkdir()
            (root / "kitserver" / "mock.img").write_bytes(b"synthetic")
            result = inspect_installation(root, include_hashes=True)
            self.assertEqual(result["files"], 2)
            self.assertEqual(result["possible_mod_directories"], ["kitserver"])
            self.assertEqual(len(result["binary_metadata"][0]["sha256"]), 64)
            self.assertEqual((root / "fixture.exe").read_bytes(), original)
            self.assertEqual(result["extension_summary"][".img"]["bytes"], 9)

    def test_cli_rejects_report_inside_installation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "report.json"
            result = subprocess.run([sys.executable, str(BASE / "tools" / "inspect_installation.py"), str(root), "--output", str(target)], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
