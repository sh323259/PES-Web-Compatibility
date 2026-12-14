"""Compare read-only x86 registry queries on Windows and Edge."""
import argparse
import json
from pathlib import Path
import subprocess
import boot50
from folder50 import FolderView
from install55 import seed, GUEST


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5174)
    args = parser.parse_args()
    if not 0 < args.port < 65536:
        parser.error("Invalid port")
    boot50.ORIGIN = f"http://127.0.0.1:{args.port}"
    out = Path("build/phase56")
    root = out/"rom"
    native = subprocess.run([str(root/"start.exe")], timeout=10).returncode
    registry = seed(r"Software\KONAMI\PES2013", GUEST)
    raw = boot50.run(FolderView(root, "start.exe", 128, registry=registry), False, 15, True)
    r = raw["runs"][0]
    guest = next((e["code"] for e in r["events"] if e["stage"] == "process_exit"), None)
    queries = [dict(x["query56"], status=x["status"]) for x in r["details"] if "query56" in x]
    report = dict(native=native, guest=guest, edge=raw["edge"], queries=queries)
    (out/"comparison.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(report)
    if native != 0x560000 or guest != native or r["outcome"] != "exit" or len(queries) != 5:
        raise SystemExit("Unexpected query results")


if __name__ == "__main__":
    main()
