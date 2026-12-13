"""Run isolated, fresh-profile startup tests in order, one browser at a time."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT=Path("build/phase416")
STOCK=[(14,7,"detail"),(14,3,"detail"),(14,5,"detail"),(14,6,"detail"),
       (14,7,"quiet"),(14,7,"detail"),(65,7,"plain")]


PLAN=[(*case,False) for case in STOCK]+[
    (14,7,"detail",True),(14,7,"detail",False),(14,7,"detail",True),
    (14,7,"quiet",True),(65,7,"plain",True),(65,7,"plain",False),
    (65,7,"plain",True),(180,7,"plain",True),(75,7,"detail",True)]


def run(lab,spec):
    seconds,mask,mode,reuse=spec
    p=subprocess.run(["node","probes/check_soak412.cjs",lab,str(seconds),str(mask),
                      f"start416-{mask}","flags",mode,"reuse" if reuse else "stock"],capture_output=True,text=True,timeout=seconds+120)
    if p.returncode:
        raise RuntimeError(p.stdout[-500:]+p.stderr)
    return Path(p.stdout.splitlines()[0]).name


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("lab",nargs="?",default="../lab")
    cli.add_argument("--resume",action="store_true")
    args=cli.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    path=ROOT/"runs.json"
    folders=json.loads(path.read_text()) if args.resume else []
    for i,spec in enumerate(PLAN):
        if i>=len(folders):
            folders.append(run(args.lab,spec))
        folder=ROOT/folders[i]
        r=json.loads((folder/"report.json").read_text())
        if not r["pass"] or (r["seconds"],r["mask"],r["mode"],r.get("reuse",False))!=spec:
            raise ValueError(folder)
        t=json.loads((folder/"timing.json").read_text())["present"]
        print(i,folder,spec,max(b-a for a,b in zip(t,t[1:]))/1000,flush=True)
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(folders))
        tmp.replace(path)
