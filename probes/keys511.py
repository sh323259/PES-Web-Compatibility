"""Check the synthetic guest sees two distinct chords with releases between them."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import boot50
from folder50 import FolderView
from match511 import MatchObserver


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5174)
    args = parser.parse_args()
    if not 0 < args.port < 65536:
        parser.error("Invalid port")
    boot50.ORIGIN = f"http://127.0.0.1:{args.port}"
    out = Path("build/phase511")
    with TemporaryDirectory() as temp:
        observer = MatchObserver(Path(temp))
        (Path(temp)/"keys").write_text("ArrowRight+x:400 ArrowRight+a:400", encoding="ascii")
        raw = boot50.run(FolderView(out/"rom", "start.exe", 128), False, 20,
                         sample_seconds=10, on_sample=observer)
    run = raw["runs"][0]
    code = next((e.get("code") for e in run["events"] if e["stage"] == "process_exit"), None)
    report = dict(edge=raw["edge"], code=code, inputs=observer.inputs,
                  passed=run["outcome"]=="exit" and code == 0x511000)
    print(report)
    (out/"chords.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
    if not report["passed"]:
        raise SystemExit("Guest did not confirm both press/release cycles")


if __name__ == "__main__":
    main()
