"""Run five matched workloads twice in opposite orders, then sustain combined load."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path("build/phase413")


def run(lab, seconds, mask):
    child = subprocess.run(["node","probes/check_soak412.cjs",lab,str(seconds),str(mask)],
                           capture_output=True,text=True,timeout=seconds+120)
    if child.returncode:
        print(child.stdout,child.stderr,file=sys.stderr)
        raise RuntimeError(f"load {mask} failed")
    folder = Path(child.stdout.splitlines()[0])
    data = json.loads((folder/"report.json").read_text(encoding="utf-8"))
    if not data["pass"] or data["mask"] != mask:
        raise ValueError("Invalid run")
    print(f"{folder.name} mask={mask} seconds={seconds} guest/s={data['rate']:.2f} restored={data['restored']}",flush=True)
    return dict(folder=folder.name,**data)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("lab",nargs="?",default="../lab")
    args=parser.parse_args()
    data=[]
    for seconds,mask in [(30,m) for m in (0,1,2,4,7,7,4,2,1,0)]+[(120,7)]:
        data.append(run(args.lab,seconds,mask))
        (ROOT/"matrix.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
