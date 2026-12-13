"""Matched Edge cases for the delayed frame regression."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT=Path("build/phase417")
# seconds, mask, periodic save seconds (0 = none), worker markers, policy, reuse
PLAN=[
    (90,7,0,False,"base",True),
    (90,7,37,True,"base",True),
    (90,6,60,False,"base",True),
    (90,3,60,True,"base",True),
    (90,7,60,True,"local",True),
    (210,7,60,True,"park",True),
    (200,7,60,True,"both",True),
    (180,7,60,False,"limit",False),
    (180,7,60,False,"limit",True),
    (180,7,60,False,"base",True),
    (180,7,60,False,"both",True),
]


def run(lab,spec):
    seconds,mask,save,staged,policy,reuse=spec
    command=["node","probes/check_soak412.cjs",lab,str(seconds),str(mask),f"start416-{mask}",
             "flags","plain","reuse" if reuse else "stock",str(save),"stages" if staged else "none",policy]
    child=subprocess.run(command,capture_output=True,text=True,timeout=seconds+120)
    if child.returncode:
        raise RuntimeError(child.stdout[-500:]+child.stderr)
    return Path(child.stdout.splitlines()[0]).name


def read_trial(folder):
    r=json.loads((folder/"report.json").read_text())
    # Early captures predate the extra metadata. Keep the original files intact.
    extra=folder/"conditions.json"
    if extra.exists():
        for k,v in json.loads(extra.read_text()).items():
            if k in ("policy417","detailed"):
                r.setdefault(k,v)
    return r


def validate(r,spec):
    seconds,mask,save,staged,policy,reuse=spec
    if (r["seconds"],r["mask"],r["delay417"],r["detailed"],r["policy417"],r["reuse"])!=spec:
        raise ValueError("Unexpected conditions")
    expected=1+(seconds//save if save else 0)
    if (r["restored"]!=expected or [s["gen"] for s in r["samples"] if s["pressed"]]!=list(range(1,expected+2))
            or next(s["gen"] for s in r["samples"] if s["boot"]==1)!=expected):
        raise ValueError("Save or restore mismatch")
    exits=[(e["boot"],e["code"],e["crashed"]) for e in r["events"] if e["type"]=="process_exit"]
    if not r["pass"] or exits!=[(0,0,False),(1,0,False)] or r["jitChecks"]!=[1]*4:
        raise ValueError("Abnormal exit or JIT")
    if any(s["peak"]<=-80 or abs(s["hz"]-441)>=10 for s in r["samples"]):
        raise ValueError("Missing tone")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("lab",nargs="?",default="../lab")
    parser.add_argument("--resume",action="store_true")
    args=parser.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    index=ROOT/"runs.json"
    folders=json.loads(index.read_text()) if args.resume else []
    for i,spec in enumerate(PLAN):
        if i>=len(folders):
            folders.append(run(args.lab,spec))
        trial=ROOT/folders[i]
        r=read_trial(trial)
        validate(r,spec)
        print(i+1,trial,spec,round(r["rate"],2),flush=True)
        tmp=index.with_suffix(".tmp")
        tmp.write_text(json.dumps(folders))
        tmp.replace(index)
