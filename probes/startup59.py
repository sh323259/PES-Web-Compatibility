"""Observe the local startup sequence without saving raw dialog or screen data."""
import argparse
import json
from pathlib import Path

import boot50
from folder50 import FolderView
from install55 import GUEST, seed
from install58 import KEY, installation


def observe(root, setup=None, continue_gpu=False):
    reg = seed(KEY, GUEST)
    reg["values"].append(dict(name="version", type="REG_SZ", data=installation(root)))
    view = FolderView(root, "pes2013.exe", registry=reg)
    result = boot50.run(view, False, 40, True, continue_gpu=continue_gpu,
                        sample_seconds=12, session_setup=setup)
    run = result["runs"][0]
    events = run["events"]
    report = {k: run.get(k) for k in ("outcome", "continuedGpu", "samples", "changes", "colored", "spanMs")}
    report.update(edge=result["edge"],
        queryStatus=[d["status"] for d in run.get("details", [])
                     if d.get("query56", {}).get("matchesCodeField")],
        installError=any("has not been installed" in e.get("text","") for e in events),
        gpuWarning=any("vram" in e.get("text","").lower() for e in events),
        firstPresentMs=next((e["ms"] for e in events if e["stage"]=="first_present"),None),
        dialogs=sum(e["stage"]=="dialog" for e in events),
        crash=any(e.get("crash") for e in events))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--port", type=int, default=5174)
    parser.add_argument("--continue-gpu", action="store_true")
    args = parser.parse_args()
    if not 0 < args.port < 65536:
        parser.error("Invalid port")
    boot50.ORIGIN = f"http://127.0.0.1:{args.port}"
    print(json.dumps(observe(args.root, continue_gpu=args.continue_gpu), indent=2))
