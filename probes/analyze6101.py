"""Bound hardware intervals by screen marks. Export aggregates only."""
import json
from collections import Counter
from pathlib import Path
from statistics import mean
from math import ceil

if __package__:
    from .scheduler68 import window
    from .analyze65 import read
else:
    from scheduler68 import window
    from analyze65 import read


def stats(values):
    v=sorted(values)
    if not v:
        raise ValueError("No measurements")
    return {k:round(x,3) for k,x in dict(avg=mean(v),min=v[0],p95=v[ceil(.95*len(v))-1],max=v[-1]).items()}


def inside(rows, lo, hi):
    selected=[r for a,r in zip(rows,rows[1:]) if lo<=a["at"]<r["at"]<=hi]
    if len(selected)<3 or any(b["at"]-a["at"]>2500 for a,b in zip(selected,selected[1:])):
        raise ValueError("Missing host samples")
    if selected[0]["at"]-lo>3000 or hi-selected[-1]["at"]>2500:
        raise ValueError("Incomplete host coverage")
    return selected


def summarize(folder,start,end):
    folder=Path(folder)
    marks=dict(read(folder,"marks"))
    host,engine=[inside(read(folder,k),marks[start],marks[end]) for k in ("host","engines")]
    groups=json.loads((folder/"topology.json").read_text())
    logical=len(host[0]["cores"])
    if sorted(i for g in groups for i in g)!=list(range(logical)):
        raise ValueError("Invalid topology")
    labels={}
    if (folder/"labels.jsonl").exists():
        for _,lookup in read(folder,"labels"):
            labels.update(lookup)
    top=Counter(r["hot"][0][1] for r in host)
    tid,freq=top.most_common(1)[0]
    hot=[(labels.get(str(i),label),v) for r in host for label,i,v in r["hot"] if i==tid]
    gpuKeys=sorted(set.intersection(*(set(r) for r in engine))-{"at"})
    if not any("/3D/" in key for key in gpuKeys):
        raise ValueError("Missing GPU engine")
    return dict(frame=window(read(folder,"ticks"),start,end),
        hostN=len(host),engineN=len(engine),threadObserved=len(hot),threadTop=freq,
        threadClass=Counter(k for k,v in hot).most_common(1)[0][0],
        hotPct=stats(v for k,v in hot),logical=logical,
        systemCpuPct=stats(mean(r["cores"]) for r in host),
        edgeCpuPct=stats(r["edge"]/logical for r in host),
        perLogical=[stats(r["cores"][i] for r in host) for i in range(logical)],
        siblingMeans=[stats(mean(r["cores"][i] for i in g) for r in host) for g in groups],
        totals={k:host[0][k] for k in ("ram","vramTotal")},
        metrics={k:stats(r[k] for r in host) for k in ("edge","renderer","gpuHost","private",
            "available","systemRamPct","gpu","memBusy","vramUsed","mhz","watts","temperature")},
        engines={k:stats(r[k] for r in engine) for k in gpuKeys})


if __name__=="__main__":
    import sys
    print(json.dumps(summarize(sys.argv[1],int(sys.argv[2]),int(sys.argv[3])),indent=2))
