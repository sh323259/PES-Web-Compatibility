"""Summarize a schema-v1 installation report offline, without printing paths."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

if __package__:
    from .inspect_installation import ARCHITECTURES, AUDIO, GRAPHICS, INPUT
else:
    from inspect_installation import ARCHITECTURES, AUDIO, GRAPHICS, INPUT


def group(name: str) -> str:
    if name in GRAPHICS or re.fullmatch(r"d3dx9_\d+\.dll", name):
        return "graphics"
    if name in INPUT:
        return "input"
    if name in AUDIO or name in {"bass.dll", "msacm32.dll"}:
        return "audio"
    return "other"


def summarize(report: dict, target: str | None = None) -> dict:
    if not isinstance(report, dict) or report.get("schema_version") != 1:
        raise ValueError("unsupported report version")
    entries = report.get("binary_metadata")
    if not isinstance(entries, list):
        raise ValueError("missing binary metadata")
    warnings = report.get("warnings")
    candidates = report.get("binary_candidates")
    if type(candidates) is not int or candidates < 0:
        candidates = None
    warning_count = len(warnings) if isinstance(warnings, list) else None
    rows = entries
    if target is not None:
        def normalized(path):
            return path.replace("\\", "/").casefold() if isinstance(path, str) else None

        rows = [row for row in entries if isinstance(row, dict)
                and normalized(row.get("relative_path")) == normalized(target)]
        if len(rows) != 1:
            raise ValueError("target missing or ambiguous")

    architectures = Counter()
    imports = {name: Counter() for name in ("graphics", "input", "audio", "other")}
    issues = Counter()
    for row in rows:
        if not isinstance(row, dict):
            issues["invalid_records"] += 1
            continue
        if "inspection_error" in row:
            issues["inspection_errors"] += 1
            continue
        if "import_warning" in row:
            issues["import_warnings"] += 1
        arch = row.get("architecture")
        if arch not in ARCHITECTURES.values():
            arch = "unknown"
            issues["unknown_architectures"] += 1
        architectures[arch] += 1
        names = row.get("imports")
        if not isinstance(names, list):
            issues["invalid_import_lists"] += 1
            continue
        unique = set()
        for name in names:
            if isinstance(name, str) and re.fullmatch(r"[\w+.-]+\.(dll|drv|ocx)", name, re.I | re.ASCII):
                unique.add(name.lower())
            else:
                issues["omitted_names"] += 1
        for name in unique:
            imports[group(name)][name] += 1
    return {
        "scope": "single_binary" if target is not None else "inventory",
        "inventory": {"candidates": candidates, "records": len(entries), "warnings": warning_count},
        "selected_records": len(rows),
        "partial": candidates != len(entries) or warning_count != 0 or bool(issues),
        "issues": dict(issues),
        "architectures": dict(architectures),
        "static_import_counts": {k: dict(sorted(v.items())) for k, v in imports.items()},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--target", help="exact installation-relative filename in the report")
    args = parser.parse_args()
    try:
        data = json.loads(args.report.read_text(encoding="utf-8-sig"))
        result = summarize(data, args.target)
    except (OSError, ValueError, RecursionError):
        print("Cannot summarize. Check the input, schema version and target.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
