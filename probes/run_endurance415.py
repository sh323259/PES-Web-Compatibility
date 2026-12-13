"""Sequential high-load endurance trials for a single local Edge instance."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path("build/phase415")
PLAN = [
    (30,"paced414-7","flags","control"),
    (30,"paced414-7","flags","trace"),
    (600,"load413-7","default","trace"),
    (600,"paced414-7","default","trace"),
    (3600,"paced414-7","flags","trace"),
]

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("lab",nargs="?",default="../lab")
    parser.add_argument("--resume",action="store_true")
    args=parser.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    index=ROOT/"runs.json"
    folders=json.loads(index.read_text()) if args.resume else []
    for i,(duration,name,jit,mode) in enumerate(PLAN):
        if i>=len(folders):
            proc=subprocess.run(["node","probes/check_soak412.cjs",args.lab,str(duration),"7",name,jit,mode],
                                capture_output=True,text=True,timeout=duration+150)
            if proc.returncode:
                raise RuntimeError(proc.stdout[-600:]+proc.stderr)
            folders.append(Path(proc.stdout.splitlines()[0]).name)
        folder=ROOT/folders[i]
        r=json.loads((folder/"report.json").read_text())
        if (not r["pass"] or (r["seconds"],r["bundle"],r["flags"],r["mode"]) !=
                (duration,name,jit=="flags",mode) or r["restored"]!=1+duration//60):
            raise ValueError(f"Invalid result in {folder}")
        print(folder,round(r["rate"],2),r.get("counts"),flush=True)
        tmp=index.with_suffix(".tmp")
        tmp.write_text(json.dumps(folders))
        tmp.replace(index)
