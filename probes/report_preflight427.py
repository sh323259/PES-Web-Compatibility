"""Check the synthetic preflight results. Never include guest paths or installation data."""
import json
import sys
from pathlib import Path


def summarize(root, since):
    def read(name):
        p = root / (name + ".json")
        if p.stat().st_mtime < since:
            raise ValueError(f"Stale preflight result: {name}")
        return json.loads(p.read_text(encoding="utf-8"))

    passed = {}
    for name, expected in {
        "api419": 5, "diag49": 4, "loader420/browser": 14,
        "loader421/browser": 18, "lifetime423/browser": 6,
        "tls410/browser": 4, "thread4101/browser": 10, "phase411/report": 2,
    }.items():
        result = read(name)
        runs = result["runs"]
        ok = result.get("pass") if name == "phase411/report" else all(r["pass"] for r in runs)
        if not ok or len(runs) != expected:
            raise ValueError(f"Failed or incomplete suite: {name}")
        passed[name] = len(runs)

    checks = {}
    for name in ("compat47", "init48"):
        if read(name)["checks"] != ["ok"] * 10:
            raise ValueError(f"Failed browser checks: {name}")
        checks[name] = 10

    restored = {}
    for name, count in {"integrity": 7, "overlay": 6, "overlay-default": 6,
                        "browser": 2, "default": 2}.items():
        report = read("snapshot424/" + name)
        cycles = report["cycles"]
        flags = [c["load"]["overlayChanged"] for c in cycles]
        wanted = [i == 3 or (name == "integrity" and i == 4) for i in range(count)]
        if not report["pass"] or flags != wanted or any(c["load"]["kind"] != "restored" for c in cycles):
            raise ValueError(f"Unexpected restore result: {name}")
        restored[name] = len(cycles)
    return {"browserChecks": checks, "syntheticRuns": passed, "browserRestores": restored, "gameExecuted": False}


if __name__ == "__main__":
    summary = summarize(Path("build"), float(sys.argv[1]))
    print(json.dumps(summary))
    Path("build/preflight427.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
