import importlib
import sys
import unittest
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch

from tools.gap418 import export_status, split_refs


class GapTests(unittest.TestCase):
    def test_name_case_and_ordinal(self):
        exports = [{"Sample": "listed", 5: "forwarded"}]
        self.assertEqual(export_status({"name": "sample"}, exports), "absent")
        self.assertEqual(export_status({"ordinal": 5}, exports), "forwarded")

    def test_duplicate_dll(self):
        self.assertEqual(export_status({"ordinal": 3}, [{}, {}]), "ambiguous")

    def test_separate_delayed_and_external(self):
        normal = dict(dll="Demo.DLL", name="Open", delayLoad=False)
        other = dict(normal, dll="other.dll")
        external, local = split_refs([normal, dict(normal, delayLoad=True), other],
                                     {"demo.dll": [{"Open": "listed"}]})
        self.assertEqual(external, [other])
        self.assertEqual([r["delayLoad"] for r in local], [False, True])
        self.assertEqual([r["counts"] for r in local], [{"listed": 1}] * 2)

    def test_unreadable_delay_is_not_zero(self):
        fake = MagicMock()
        pe = fake.PE.return_value.__enter__.return_value
        pe.OPTIONAL_HEADER.DATA_DIRECTORY = [NS(VirtualAddress=1)] * 14
        pe.DIRECTORY_ENTRY_IMPORT = [NS(dll=b"demo.dll", imports=[NS(name=b"Open")])]
        pe.DIRECTORY_ENTRY_DELAY_IMPORT = []
        with patch.dict(sys.modules, {"pefile": fake}):
            reader = importlib.import_module("tools.compare_imports").imports
            with self.assertRaises(ValueError):
                reader("sample")
            missing = []
            self.assertEqual(reader("sample", unreadable=missing)[0]["name"], "Open")
            self.assertEqual(missing, ["delayed"])
