"""Local installation diagnostics. Share only guest-relative paths and a numeric version."""
import argparse
import json
from pathlib import Path
import re
import winreg

import boot50
from folder50 import FolderView
from install55 import GUEST, seed

KEY = r"Software\KONAMI\PES2013"
OUT = Path("build/phase58")


def installation(root):
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, KEY, 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_WOW64_32KEY) as handle:
        directory, kind = winreg.QueryValueEx(handle, "installdir")
        if kind != winreg.REG_SZ or not root.samefile(directory):
            raise ValueError("Selected folder does not match 32-bit install directory")
        version, kind = winreg.QueryValueEx(handle, "version")
        if kind != winreg.REG_SZ or not re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,5}){1,3}", version):
            raise ValueError("Expected a dotted numeric REG_SZ version")
    return version


def observe(root, version, seconds):
    registry = seed(KEY, GUEST)
    if version is not None:
        registry["values"].append(dict(name="version", type="REG_SZ", data=version))
    view = FolderView(root, "pes2013.exe", registry=registry)
    result = boot50.run(view, False, seconds, True)
    run = result["runs"][0]
    details = run.get("details", [])
    queries = []
    for item in details:
        if "guest57" not in item or item["status"] != 0:
            continue
        seq = item["seq"]
        q = next((d for d in details if d.get("seq") == seq+1 and "query56" in d), None)
        queries.append(dict(openSeq=seq, hasVersion=item["guest57"]["version"] == "REG_SZ",
                            hasDirectory=item["guest57"]["installdir"] == "REG_SZ",
                            category=q["category57"] if q else None,
                            matchesCodeField=q["query56"].get("matchesCodeField") if q else None,
                            status=q["status"] if q else None))
    events = run["events"]
    return dict(mode="directory+version" if version else "directory",
                edge=result["edge"], seconds=seconds, lookups=queries,
                versionQueries=sum(d.get("target") == "version" and "query56" in d for d in details),
                installDialogMs=[e["ms"] for e in events if e["stage"] == "dialog"
                                 and e.get("text") == "Pro Evolution Soccer 2013 has not been installed."],
                present=any(e["stage"] == "first_present" for e in events),
                outcome=run["outcome"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--port", type=int, default=5174)
    args = parser.parse_args()
    if not 0 < args.port < 65536 or OUT.resolve().is_relative_to(args.root.resolve()):
        parser.error("Invalid port or output directory")
    boot50.ORIGIN = f"http://127.0.0.1:{args.port}"
    version = installation(args.root)
    OUT.mkdir(parents=True, exist_ok=True)
    runs = []
    for value in (None, version):
        row = observe(args.root, value, 20)
        runs.append(row)
        (OUT/"comparison.json").write_text(json.dumps(runs, indent=2)+"\n", encoding="utf8")
        print(row, flush=True)


if __name__ == "__main__":
    main()
