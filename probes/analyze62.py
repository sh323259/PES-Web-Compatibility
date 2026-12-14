"""Analyze closed windows of worker and Windows host counters."""
from pathlib import Path
from math import ceil
import json


def read(folder):
    batches = []
    with (folder / "meter.jsonl").open("rb") as stream:
        offset = 0
        for line in stream:
            batch = json.loads(line)
            batch["offset"] = offset
            batches.append(batch)
            offset += len(line)
    host = [json.loads(line) for line in (folder / "host.jsonl").read_text().splitlines()]
    for b in batches:
        rows = [row for row in host if row["meterBytes"] == b["offset"]]
        b["host"] = rows[1:]  # First interval may straddle the mode switch.
    return batches


def intervals(frames):
    if len(frames) >= 5000 or len(frames) < 2:
        raise ValueError("Empty or clipped recording")
    for a, b in zip(frames, frames[1:]):
        dt, tick, gdi, msg, ticks, sleep, swap, draw, other, calls, outside, submit, count = (
            y-x for x, y in zip(a[:13], b[:13]))
        if dt <= 0 or tick < -0.05 or tick > dt + .05 or outside > .001:
            raise ValueError("Clock or API accounting error")
        yield dict(ms=dt, tick=tick, tickRest=tick-swap-draw-other, gdi=gdi, message=msg,
                   residual=dt-tick-gdi-msg, ticks=ticks, sleepRequest=sleep, swap=swap,
                   d3dOther=draw, otherApi=other, calls=calls, submit=submit, submits=count,
                   fence=a[13])


def mean(values):
    return round(sum(values)/len(values), 4)


def summary(rows):
    if not rows:
        return {}
    result = {k: mean([r[k] for r in rows]) for k in rows[0] if k != "fence"}
    span = sum(r["ms"] for r in rows)
    result.update(intervals=len(rows), spanMs=round(span, 3), fps=round(1000*len(rows)/span, 3))
    for k in ("ms", "fence"):
        values = sorted(r[k] for r in rows if r[k] is not None and r[k] >= 0)
        if values:
            result[k+"Dist"] = dict(n=len(values), **{f"p{q}":round(values[ceil(len(values)*q/100)-1],3)
                                                      for q in (50,95,99,100)})
    return result


def analyze(batches):
    modes = {b["prev"]["mode"] for b in batches}
    if len(modes) != 1:
        raise ValueError("Separate diagnostic modes")
    rows = [r for b in batches for r in intervals(b["prev"]["frames"])]
    host = [h for b in batches for h in b["host"]]
    if not host or any(h["otherEdge"] < 0 for h in host):
        raise ValueError("Invalid host counters")
    mode = modes.pop()
    result = dict(mode=mode, samples=[b["end"] for b in batches],
                model=host[0]["model"], hostSamples=len(host),
                host={k: mean([h[k] for h in host]) for k in ("gpu3D","gpuHost","renderer","otherEdge")},
                maxGpu3D=max(h["gpu3D"] for h in host),
                all=summary(rows), slow=summary([r for r in rows if r["ms"] > 100]),
                fast=summary([r for r in rows if r["ms"] <= 100]))
    if mode != "detail":
        for group in ("all", "slow", "fast"):
            for key in ("calls", "submit", "submits", "swap", "d3dOther", "otherApi", "tickRest"):
                result[group].pop(key, None)
    return result


def select(batches, *ranges, quiet=False):
    if any(a >= z or a % 4 or z % 4 for a, z in ranges):
        raise ValueError("Use increasing four-sample boundaries")
    selected = [b for b in batches if b["quiet"] == quiet and
                any(a < b["end"] <= z for a, z in ranges)]
    if [b["end"] for b in selected] != [n for a,z in ranges for n in range(a+4,z+1,4)]:
        raise ValueError("Incomplete selection")
    return analyze(selected)



if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("ranges", nargs="+", help="Start-end sample pairs, e.g. 144-180 200-224")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    ranges = [tuple(map(int, pair.split("-"))) for pair in args.ranges]
    print(json.dumps(select(read(args.folder), *ranges, quiet=args.quiet), indent=2))
