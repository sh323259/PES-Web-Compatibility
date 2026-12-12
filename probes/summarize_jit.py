"""Summarize the balanced Phase 4.6 experiment using worker wall time only."""
import json
from pathlib import Path
from statistics import median

PROFILES = ("default", "flags", "x87", "both", "off")


def summarize(data):
    trials = data["trials"]
    if len(trials) != 25 or data["modes"] != ["integer", "select", "memory", "float"]:
        raise ValueError("expected five rotations and four workloads")
    summary = {}
    baseline = trials[0]["cfg"]
    for i, row in enumerate(trials):
        profile = PROFILES[(i // 5 + i % 5) % 5]
        if row["profile"] != profile:
            raise ValueError("unbalanced run order")
        expected = dict(baseline, flagLocals=int(profile in ("flags", "both")),
                        x87Locals=int(profile in ("x87", "both")), jitDisabled=int(profile == "off"))
        if row["cfg"] != expected or row["after"]["wasm"]["guestRamMB"] != 1024:
            raise ValueError("unexpected configuration")
        host = row["host"]
        if len(host) != 4 or any(len(a) != 10 or min(a) <= 0 for a in host):
            raise ValueError("invalid worker wall times")
        if row["warm"] != [median(a[3:]) for a in host]:
            raise ValueError("warm median mismatch")
    for name in PROFILES:
        rows = [t for t in trials if t["profile"] == name]
        summary[name] = {
            "firstUs": [median(t["host"][k][0] for t in rows) for k in range(4)],
            "warmUs": [median(t["warm"][k] for t in rows) for k in range(4)],
            "compiled": [t["compiled"] for t in rows],
        }
    return summary


if __name__ == "__main__":
    data = json.loads(Path("build/jit46.json").read_text(encoding="utf-8"))
    data["summary"] = summarize(data)
    print(json.dumps(data["summary"], indent=2))
    Path("build/Phase4.6-data.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
