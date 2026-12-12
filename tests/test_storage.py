"""Small independent checks of the data stored by the Phase 4.3 fixture."""
import io
import unittest
import zipfile
import zlib

from probes.make_storage import CROSS, add_bank, bank, memory_config, prefix_crc


class StorageTests(unittest.TestCase):
    def test_ram_in_bytes(self):
        for mib in (768, 1024, 1536):
            self.assertEqual(memory_config(mib), {"ram": mib << 20})

    def test_invalid_profiles(self):
        for mib in (0, -1, 512, 768.0, 2048, "1024", True):
            with self.subTest(mib=mib), self.assertRaises(ValueError):
                memory_config(mib)

    def test_marker_layout_and_crc(self):
        size = 1024 * 1024
        crc = prefix_crc(size)
        for i in (0, 19, 40):
            fp = io.BytesIO()
            bank(fp, i, size)
            data = fp.getvalue()
            self.assertEqual(len(data), size)
            self.assertEqual(data[:4], b"\x00\x00BA")
            self.assertEqual(data[524286:524290], b"\x12\x34\x56\x78")
            self.assertEqual(data[-4:], bytes([i, 0, 0x52, 0x51]))
            self.assertEqual(zlib.crc32(data), zlib.crc32(data[-4:], crc))

    def test_minimum_size(self):
        with self.assertRaises(ValueError):
            prefix_crc(CROSS + 7)

    def test_archive_interleaves_regular_entries(self):
        fp = io.BytesIO()
        size = CROSS + 8
        with zipfile.ZipFile(fp, "w") as writer:
            writer.writestr("start", b"first")
            add_bank(writer, 40, size, prefix_crc(size))
            writer.writestr("end", b"last")
        with zipfile.ZipFile(fp) as reader:
            self.assertIsNone(reader.testzip())
            self.assertEqual(reader.read("end"), b"last")
            self.assertEqual(reader.read("rom/bank40.bin")[-4:], b"\x28\x00RQ")
