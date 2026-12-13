"""Phase 4.14 matched guest trials. Use --resume only for an interrupted batch."""
import argparse
import json
from pathlib import Path
import subprocess
if __package__:
    from .report_load413 import measure
else:
    from report_load413 import measure

ROOT = Path("build/phase414")
PLAN = [(f"cpu414-{k}-{ms}", False) for k,ms in
        [(1500,16),(0,1),(750,16),(300,1),(300,16),(750,1),(0,16),(1500,1)]]
PLAN += [(name, True) for name in ("cpu414-1500-1","cpu414-1500-16")]
PLAN += [(name, flags) for name in ("paced414-2","load413-7","paced414-7") for flags in (False,True)]
PLAN += [("load413-4",False)]
# Reverse the full combined comparison, then repeat the two endpoints.
PLAN += [("paced414-7", True), ("paced414-7", False),
         ("load413-7", True), ("load413-7", False),
         ("cpu414-0-1", False), ("cpu414-1500-16", False)]


def validate(row, spec):
    name, flags = spec
    mask = 2 if name.startswith("cpu") else int(name[-1])
    if (row["bundle"],row["flags"],row["mask"],row["seconds"]) != (name,flags,mask,10):
        raise ValueError("Wrong workload")
    if row["jitChecks"] != [int(flags)]*4:
        raise ValueError("JIT changed")
    return measure(row)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("lab",nargs="?",default="../lab")
    parser.add_argument("--resume",action="store_true")
    args=parser.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    path=ROOT/"matrix.json"
    rows=json.loads(path.read_text()) if args.resume else []
    if len(rows)>len(PLAN):
        raise ValueError("Unexpected matrix length")
    for i,spec in enumerate(PLAN):
        name,flags=spec
        if i>=len(rows):
            mask="2" if name.startswith("cpu") else name[-1]
            proc=subprocess.run(["node","probes/check_soak412.cjs",args.lab,"10",mask,name,
                                 "flags" if flags else "default"],capture_output=True,text=True,timeout=110)
            if proc.returncode:
                raise RuntimeError(proc.stdout+proc.stderr)
            folder=Path(proc.stdout.splitlines()[0])
            rows.append(dict(folder=folder.name,**json.loads((folder/"report.json").read_text())))
        m=validate(rows[i],spec)
        print(name,flags,round(m["rate"],3),flush=True)
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows,indent=2))
        tmp.replace(path)
