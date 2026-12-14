"""Check synchronization handoff in the browser with an original x86 probe."""
import argparse
from pathlib import Path

import boot50
from folder50 import FolderView


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5174)
    args = parser.parse_args()
    if not 0 < args.port < 65536:
        parser.error("Invalid port")
    boot50.ORIGIN = f"http://127.0.0.1:{args.port}"
    view = FolderView(Path("build/phase512/rom"), "start.exe", 128)
    result = boot50.run(view, False, 30)
    run = result["runs"][0]
    code = next((e.get("code") for e in run["events"] if e["stage"] == "process_exit"), None)
    print(result["edge"], run["outcome"], code)
    if run["outcome"] != "exit" or code != 0x512000:
        raise SystemExit("SignalObjectAndWait check failed")


if __name__ == "__main__":
    main()
