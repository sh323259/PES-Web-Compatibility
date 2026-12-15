"""Single-variable timing and cumulative counter deltas for x87 and push runs."""
import json
from pathlib import Path
if __package__:
    from .analyze63 import measure
    from .analyze65 import read
else:
    from analyze63 import measure
    from analyze65 import read


def timing(ticks, slot, start, end):
    if slot not in (10,11):
        raise ValueError("Unknown slot")
    batches = []
    for b in ticks:
        if start < b["sample"] <= end:
            frames = []
            for f in b["frames"]:
                if (len(f) != 13 or f[10:] != [0,0,1] or f[19-slot] != 11-slot):
                    raise ValueError("Unexpected companion setting or telemetry")
                frames.append(f[:8]+[f[slot-2]])
            batches.append(dict(sample=b["sample"], frames=frames))
    result = measure(batches, start, end)
    result["enabled"] = result.pop("flags")
    return result


def counters(rows, start, end):
    window = [r for r in rows if start <= r[0] <= end]
    if (start >= end or start%4 or end%4 or
            [r[0] for r in window] != list(range(start,end+1,4)) or
            len({tuple(r[1:3]) for r in window}) != 1 or
            any(len(r)!=9 for r in window) or
            any(y<x for a,b in zip(window,window[1:]) for x,y in zip(a[3:],b[3:]))):
        raise ValueError("Missing interval, mode change or counter reset")
    blocks,xh,xf,inv,ph,pf = [b-a for a,b in zip(window[0][3:],window[-1][3:])]
    x,p = window[0][1:3]
    if not blocks or (not x and xh) or (not p and ph):
        raise ValueError("Unexpected counter activity")
    def stats(hit,fill):
        return dict(hit=hit, fill=fill, hitPct=round(100*hit/(hit+fill),3) if hit+fill else None)
    return dict(samples=[start,end], modes=[x,p], blocks=blocks,
                x87=stats(xh,xf), invalidations=inv, push=stats(ph,pf))


def report(folder, slot, start):
    ticks = read(folder, "ticks")
    rows = read(folder, "locality")
    runs = [timing(ticks,slot,a+8,a+20) for a in range(start,start+80,20)]
    counts = [counters(rows,a+8,a+16) for a in (start+80,start+100)]
    order = [0,1,1,0] if slot==10 else [1,0,0,1]
    if ([r["enabled"] for r in runs]!=order or
            [r["modes"] for r in counts]!=([[0,1],[1,1]] if slot==10 else [[0,1],[0,0]])):
        raise ValueError("Unexpected mode order")
    def aggregate(on):
        part = [r for r in runs if r["enabled"]==on]
        ms = sum(r["ms"] for r in part)
        return dict(enabled=on,fps=round(1000*sum(r["intervals"] for r in part)/ms,3),
                    mips=round(sum(r["instructions"] for r in part)/ms/1000,3))
    return dict(slot=slot, runs=runs, counters=counts, pooled=[aggregate(i) for i in (0,1)])


if __name__ == "__main__":
    import sys
    print(json.dumps(report(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3])),indent=2))
