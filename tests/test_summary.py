"""Only synthetic reports. No installation or network required."""
import json
import unittest

from tools.summarize_report import summarize


def report(*rows):
    return {"schema_version": 1, "binary_candidates": len(rows),
            "binary_metadata": list(rows), "warnings": []}


class SummaryTests(unittest.TestCase):
    def test_scope_and_counts(self):
        data = report(
            {"relative_path": "bin/app.exe", "architecture": "x86",
             "imports": ["D3DX9_43.DLL", "d3dx9_43.dll", "xinput1_3.dll", "dsound.dll"]},
            {"relative_path": "helper.exe", "architecture": "x64",
             "imports": ["D3D8.DLL", "winspool.drv"]})
        full = summarize(data)
        self.assertFalse(full["partial"])
        self.assertEqual(full["architectures"], {"x86": 1, "x64": 1})
        self.assertEqual(full["static_import_counts"]["other"], {"winspool.drv": 1})
        one = summarize(data, r"BIN\App.exe")
        self.assertEqual(one["static_import_counts"], {
            "graphics": {"d3dx9_43.dll": 1}, "input": {"xinput1_3.dll": 1},
            "audio": {"dsound.dll": 1}, "other": {}})
        with self.assertRaises(ValueError):
            summarize(data, "app.exe")

    def test_incomplete_data_does_not_expose_paths(self):
        data = report({"relative_path": "secret/foo.exe", "inspection_error": "secret"},
                      {"import_warning": "secret", "imports": [r"C:\secret\bad.dll", "ok.dll"]},
                      {"architecture": "x86"})
        data["warnings"] = ["could not scan secret"]
        out = summarize(data)
        self.assertTrue(out["partial"])
        self.assertEqual(out["issues"], {"inspection_errors": 1, "import_warnings": 1,
                         "unknown_architectures": 1, "invalid_import_lists": 1, "omitted_names": 1})
        self.assertNotIn("secret", json.dumps(out))
        self.assertEqual(out["static_import_counts"]["other"], {"ok.dll": 1})

    def test_truncation_and_missing_fields(self):
        data = report()
        data["binary_candidates"] = 3
        self.assertTrue(summarize(data)["partial"])
        del data["binary_candidates"]
        self.assertTrue(summarize(data)["partial"])
        with self.assertRaises(ValueError):
            summarize({"schema_version": 1})
        with self.assertRaises(ValueError):
            summarize({"schema_version": 2, "binary_metadata": []})
