"""Summarize a local lookup trace without exporting paths or registry data."""
import argparse
import json
from pathlib import Path
import winreg


def host_view(root, flag):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\KONAMI\PES2013",
                            0, winreg.KEY_QUERY_VALUE | flag) as key:
            directory, kind = winreg.QueryValueEx(key, "installdir")
            return {"type": kind, "matchesRoot": kind == winreg.REG_SZ and root.samefile(directory)}
    except OSError as error:
        return {"error": error.winerror}


def summarize(path):
    raw = json.loads(path.read_text(encoding="utf8"))
    run = raw["runs"][0]
    details = run.get("details", [])
    calls = [x for x in details if "lookup" in x]
    if not calls:
        raise ValueError("No dispatcher records. Use --lookup-trace.")
    groups = {}
    for call in calls:
        counts = groups.setdefault(call["lookup"], {"total": 0, "failed": 0})
        counts["total"] += 1
        counts["failed"] += int(call["failed"])
    opens = [{k: x[k] for k in ("seq", "hive", "explicitWow", "viewFlags", "status") if k in x}
             for x in calls if x["target"] in ("product-key", "install-subkey") and "hive" in x]
    return {"edge": raw["edge"], "outcome": run["outcome"], "counts": groups,
            "installOpens": opens, "dialogs": [x["seq"] for x in details if "dialogCall" in x],
            "dialogMs": [x["ms"] for x in run["events"] if x["stage"] == "dialog"],
            "firstPresent": any(x["stage"] == "first_present" for x in run["events"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("records", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps({"host32": host_view(args.root, winreg.KEY_WOW64_32KEY),
                      "host64": host_view(args.root, winreg.KEY_WOW64_64KEY),
                      "runs": [summarize(p) for p in args.records]}, indent=2))
