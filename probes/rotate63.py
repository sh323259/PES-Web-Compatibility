"""Equal warm-up and sample counts at a stationary pre-kickoff scene."""
import argparse
import json
import time
from pathlib import Path


def rotate(folder, modes, warm=12, window=16):
    ticks = folder / "ticks.jsonl"
    changes = folder / "changes.jsonl"
    deadline = time.monotonic()+len(modes)*120
    def wait_for(path, previous):
        while time.monotonic() < deadline and not (folder/"stop").exists():
            if path.exists():
                lines = path.read_bytes().splitlines()
                if lines:
                    try:
                        row = json.loads(lines[-1])
                    except ValueError:
                        continue
                    if row["sample"] > previous:
                        return row["sample"]
            time.sleep(.25)
        raise TimeoutError("No new samples")
    for mode in modes:
        previous = wait_for(changes, -1) if changes.exists() else -1
        with (folder / "flags").open("x", encoding="ascii") as out:
            out.write('reset'+str(mode))
        change = wait_for(changes, previous)
        end = change+warm+window
        wait_for(ticks, end-1)
        print(mode, change+warm, end, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("modes", choices=["0110","1001","0","1"])
    args = parser.parse_args()
    rotate(args.folder,args.modes)
