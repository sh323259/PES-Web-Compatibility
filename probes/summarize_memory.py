"""Validate and consolidate Phase 4.5 reports, using equally sized comparison groups."""
import json
from pathlib import Path
from statistics import median


def summarize(profile, report):
    if profile != report["profile"]:
        raise ValueError("profile mismatch")
    storage = [s for s in report["samples"] if s["mode"] == "large"]
    coast = [s for s in report["samples"] if s["mode"] == "coast"]
    if len(storage) != report["cycles"] or len(storage) < 3 or len(coast) != 1:
        raise ValueError("need at least three storage runs and one coast run")
    for s in report["samples"]:
        if s["memory"]["wasm"]["guestRamMB"] != profile or s["presents"] <= 0:
            raise ValueError("RAM mismatch or stalled renderer")
    for i, s in enumerate(storage, 1):
        expected = ["ok"] * 10
        if i > 1:
            expected[7] = "saved"
        if s["iteration"] != i or s["checks"] != expected:
            raise ValueError("storage regression")
    return dict(activeMiB=median(s["active"]["privateMiB"] for s in storage[:3]),
                closedMiB=median(s["closed"]["privateMiB"] for s in storage[:3]),
                allClosedRangeMiB=[f(s["closed"]["privateMiB"] for s in storage) for f in (min, max)],
                coastSHA256=coast[0]["sha256"])


def main():
    profiles = []
    for mib in (1536, 1024, 768):
        report = json.loads(Path(f"build/ram-{mib}.json").read_text(encoding="utf-8"))
        report["summary"] = summarize(mib, report)
        profiles.append(report)
    if len({p["edge"] for p in profiles}) != 1 or len({p["summary"]["coastSHA256"] for p in profiles}) != 1:
        raise ValueError("browser or image mismatch across profiles")
    for p in profiles:
        print(p["profile"], p["summary"])
    Path("build/Phase4.5-data.json").write_text(json.dumps(profiles, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
