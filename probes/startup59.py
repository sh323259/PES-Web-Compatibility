"""Observe the local startup sequence without saving raw dialog or screen data."""
import argparse
import json
from pathlib import Path

import boot50
from folder50 import FolderView
from install55 import GUEST, seed
from install58 import KEY, installation


def observe(root, setup=None, continue_gpu=False, *, vram_mib=256, sample_seconds=12, on_sample=None, trace_interval=0,
            save_path=None, audio_meter=False, visible=False):
    reg = seed(KEY, GUEST)
    reg["values"].append(dict(name="version", type="REG_SZ", data=installation(root)))
    view = FolderView(root, "pes2013.exe", registry=reg, vram_mib=vram_mib)
    result = boot50.run(view, False, 28+sample_seconds, True, continue_gpu=continue_gpu,
                        sample_seconds=sample_seconds, session_setup=setup, on_sample=on_sample,
                        trace_interval=trace_interval, save_path=save_path, audio_meter=audio_meter,
                        visible=visible)
    run = result["runs"][0]
    events = run["events"]
    report = {k: run.get(k) for k in ("outcome", "continuedGpu", "samples", "changes", "colored", "spanMs")}
    details = run.get("details", [])
    first_dialog = next((d["seq"] for d in details if "dialogCall" in d), None)
    report.update(edge=result["edge"], vramMiB=vram_mib,
        videoMemory=[d["memory"] for d in details if "memory" in d and "graphics" in d][:8],
        graphicsBeforeDialog=list(dict.fromkeys(
            d["graphics"] for d in details if "graphics" in d and
            (first_dialog is None or d["seq"] < first_dialog))),
        lastSampledApi=next((d.get("last") for d in reversed(details) if d.get("sample")), None),
        queryStatus=[d["status"] for d in run.get("details", [])
                     if d.get("query56", {}).get("matchesCodeField")],
        installError=any("has not been installed" in e.get("text","") for e in events),
        gpuWarning=any("vram" in e.get("text","").lower() for e in events),
        firstPresentMs=next((e["ms"] for e in events if e["stage"]=="first_present"),None),
        dialogs=sum(e["stage"]=="dialog" for e in events),
        crash=any(e.get("crash") for e in events))
    if save_path is not None:
        report.update(restoredBytes=run.get("restoredBytes"), savedBytes=run.get("savedBytes"))
    if trace_interval:
        report["timeline"] = run.get("timeline", [])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--port", type=int, default=5174)
    parser.add_argument("--continue-gpu", action="store_true")
    parser.add_argument("--vram-mib", type=int, default=256, help="DirectDraw VRAM in MiB (default 256, use 64 for the previous profile)")
    parser.add_argument("--sample-seconds", type=int, default=12)
    parser.add_argument("--trace-interval", type=int, default=0,
                        help="Record counters every N screen samples (0 disables)")
    args = parser.parse_args()
    if args.trace_interval < 0:
        parser.error("Expected a non-negative trace interval")
    if args.sample_seconds < 1:
        parser.error("Expected a positive sampling duration")
    if not 0 < args.port < 65536:
        parser.error("Invalid port")
    boot50.ORIGIN = f"http://127.0.0.1:{args.port}"
    print(json.dumps(observe(args.root, continue_gpu=args.continue_gpu,
                             vram_mib=args.vram_mib, sample_seconds=args.sample_seconds,
                             trace_interval=args.trace_interval), indent=2))
