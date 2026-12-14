"""Summarize a visually verified play window from frames61 capture."""
import argparse
import json
from math import ceil, isfinite
from pathlib import Path
from statistics import fmean


def summarize(times):
    if len(times) < 2 or not all(map(isfinite, times)):
        raise ValueError("Need at least two finite timestamps")
    intervals = [round(b-a, 4) for a, b in zip(times, times[1:])]
    return distribution(intervals)


def pooled(windows):
    """Pool durations without adding gaps between selected windows."""
    intervals = []
    last = -1
    for w in windows:
        start, end = w["samples"]
        if start < last or end <= start:
            raise ValueError("Overlapping or unordered windows")
        last = end
        times = w["presentOffsetsMs"]
        intervals.extend(round(b-a, 4) for a, b in zip(times, times[1:]))
    if not intervals:
        raise ValueError("No intervals")
    return distribution(intervals)


def distribution(intervals):
    ordered = sorted(intervals)
    if ordered[0] < 0 or ordered[-1] <= 0:
        raise ValueError("Invalid clock")
    n = len(ordered)
    mean = fmean(ordered)
    return dict(
        intervals=n, spanMs=round(sum(intervals), 3),
        fps=round(1000/mean, 3), meanMs=round(mean, 3),
        low1Fps=round(1000/fmean(ordered[-ceil(n/100):]), 3),
        **{f"p{q}Ms": round(ordered[ceil(q*n/100)-1], 3) for q in (50, 95, 99)},
        maxMs=round(ordered[-1], 3),
        worstOffsetMs=round(sum(intervals[:intervals.index(ordered[-1])]), 3),
        over60Hz=sum(x > 1000/60 for x in intervals),
        over30Hz=sum(x > 1000/30 for x in intervals),
        over50Ms=sum(x > 50 for x in intervals),
        over100Ms=sum(x > 100 for x in intervals))


def window(batches, start, end):
    marks = {}
    events = []
    last = -1
    for batch in batches:
        n = batch["sample"]
        at = batch["at"]
        if batch["overflow"] or n <= last or not isfinite(at):
            raise ValueError("Incomplete or unordered capture")
        previous = marks.get(last, 0)
        for kind, t in batch["events"]:
            if kind not in ("present", "submit") or not previous <= t <= at:
                raise ValueError("Invalid frame event")
            previous = t
        if at < previous:
            raise ValueError("Invalid marker")
        marks[n] = at
        last = n
        if start < n <= end:
            events.extend(batch["events"])
    if start >= end or start not in marks or end not in marks:
        raise ValueError("Select two recorded markers in order")
    times = [t for kind, t in events if kind == "present"]
    return dict(samples=[start, end], windowMs=round(marks[end]-marks[start], 3),
                canvasSubmits=len(events)-len(times), present=summarize(times),
                presentOffsetsMs=[round(t-marks[start], 4) for t in times])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("start", type=int)
    parser.add_argument("end", type=int)
    args = parser.parse_args()
    with args.capture.open(encoding="utf8") as stream:
        print(json.dumps(window(map(json.loads, stream), args.start, args.end)))
