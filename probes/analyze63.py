"""Frame-aligned v86 counter deltas in stable, single-mode measurement windows."""
import argparse
import json
from math import ceil
from pathlib import Path


def measure(batches, start, end):
    selected = [b for b in batches if start < b["sample"] <= end]
    if (start % 4 or end % 4 or not selected or
            [b["sample"] for b in selected] != list(range(start+4, end+1, 4)) or
            any(not 0 < len(b["frames"]) < 5000 for b in selected)):
        raise ValueError("Incomplete frame window")
    frames = [f for b in selected for f in b["frames"]]
    modes = {(f[7], f[8]) for f in frames}
    if len(frames) < 2 or len(modes) != 1 or frames[0][7] != 0:
        raise ValueError("Expected one enabled JIT configuration")
    deltas = []
    instructions = 0
    for a,b in zip(frames, frames[1:]):
        if not 0 < b[0]-a[0] < 2000 or any(y<x for x,y in zip(a[2:7],b[2:7])):
            raise ValueError("Clock gap or counter reset")
        deltas.append(b[0]-a[0])
        instructions += (b[1]-a[1]) % (1 << 32)
    ticks, switches, reschedules, urgent, empty = (b-a for a,b in zip(frames[0][2:7],frames[-1][2:7]))
    if not ticks or not instructions:
        raise ValueError("No guest work")
    n = len(deltas)
    span = sum(deltas)
    return dict(samples=[start,end], flags=frames[0][8], intervals=n, ms=round(span,3),
                fps=round(n*1000/span,3), p95=round(sorted(deltas)[ceil(n*.95)-1],3),
                maxMs=round(max(deltas),3), over100=sum(x>100 for x in deltas),
                instructions=instructions, ticks=ticks, switches=switches,
                selfReschedule=reschedules, urgentTicks=urgent, noRunnable=empty,
                mips=round(instructions/span/1000,3), perTick=round(instructions/ticks,1),
                perFrame=round(instructions/n), switchesPerFrame=round(switches/n,2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("start", type=int)
    parser.add_argument("end", type=int)
    args = parser.parse_args()
    with args.capture.open(encoding="utf8") as stream:
        print(json.dumps(measure(map(json.loads,stream),args.start,args.end)))
