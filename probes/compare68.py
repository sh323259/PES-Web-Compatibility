"""Compare unmodified Phase 6.6 and live scheduler sources in separate Bun processes."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory

BASE = "2239f55"
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "bottleship-v080"


def compare(bun):
    with TemporaryDirectory() as tmp:
        # Reconstruct only these two files, without checking out or editing either tree.
        folder = Path(tmp)/"src/worker/core/scheduler"
        folder.mkdir(parents=True)
        args = ["git", "-C", str(SOURCE)]
        for name in ("scheduler.ts", "wait-engine.ts"):
            path = "src/worker/core/scheduler/"+name
            (folder/name).write_bytes(subprocess.check_output([*args,"show","HEAD:"+path]))
        patch = subprocess.check_output(["git","-C",str(ROOT),"show",BASE+":runtime/integration.patch"])
        subprocess.run(["git","apply","--no-index","--include=src/worker/core/scheduler/scheduler.ts",
                        "--include=src/worker/core/scheduler/wait-engine.ts","-"],cwd=tmp,input=patch,check=True)
        result = {}
        for version in ("old","new","new","old","new","old","old","new"):
            env = os.environ.copy()
            env.pop("SCHEDULER_BASELINE",None)
            if version == "old":
                env["SCHEDULER_BASELINE"] = str(folder)
            record = subprocess.check_output([bun,str(ROOT/"probes/scheduler67.ts")],env=env)
            result.setdefault(version,[]).append(json.loads(record.splitlines()[-1]))
        for version in ("old","new"):
            result[version+"Median"] = {k:median(r[k] for r in result[version])
                                        for k in ("tickMs","emptySignalMs")}
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bun",default="bun")
    print(json.dumps(compare(parser.parse_args().bun),indent=2))
