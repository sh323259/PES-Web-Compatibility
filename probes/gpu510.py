"""Compare the guest D3D9 adapter and DirectDraw video memory in isolated x86 runs."""
import argparse
import json
from pathlib import Path
import boot50
from folder50 import FolderView

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5174)
    args = parser.parse_args()
    if not 0 < args.port < 65536:
        parser.error("Invalid port")
    boot50.ORIGIN = f"http://127.0.0.1:{args.port}"
    out = Path("build/phase510")
    rows = []
    for budget in (None, 256):
        view = FolderView(out/"rom", "start.exe", 128, vram_mib=budget)
        raw = boot50.run(view, False, 15, True)
        run = raw["runs"][0]
        code = next((e["code"] for e in run["events"] if e["stage"] == "process_exit"), None)
        row = dict(configuredMiB=budget, edge=raw["edge"], code=code,
                   graphics=[d["graphics"] for d in run.get("details",[]) if "graphics" in d],
                   passed=run["outcome"]=="exit" and code == (0x51000000 | (256 << 12) | (budget or 64)))
        if code is not None and code >> 24 == 0x51:
            row.update(ddrawMiB=code & 4095, textureMiB=(code >> 12) & 4095)
        print(row, flush=True)
        rows.append(row)
    (out/"comparison.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    if not all(r["passed"] for r in rows):
        raise SystemExit("Unexpected adapter or DirectDraw result")
