"""Summarize isolated engine trials without raw guest data."""
import json
from pathlib import Path
if __package__:
    from .analyze63 import measure
else:
    from analyze63 import measure


def controls(ticks, starts):
    rows = []
    for start in starts:
        row = measure(ticks, start, start+16)
        frames = [f for b in ticks if start < b["sample"] <= start+16 for f in b["frames"]]
        if any(len(f) != 10 for f in frames) or frames[-1][9] < frames[0][9]:
            raise ValueError("Invalid code generation counter")
        rows.append(dict(samples=row["samples"], shuffle=row["flags"],
                         intervals=row["intervals"], ms=row["ms"], fps=row["fps"],
                         p95=row["p95"], cumulativeEmits=frames[-1][9]))
    if [r["shuffle"] for r in rows] != [0, 1, 1, 0]:
        raise ValueError("Expected ABBA")
    return rows


def census(records, start, end):
    rows = [(n, r) for n, r in records if start < n <= end]
    if not rows or [n for n, _ in rows] != list(range(start+4, end+1, 4)):
        raise ValueError("Incomplete window")
    totals = dict(counted=0, retired=0, simd=0, x87=0, shufps=0)
    for _, r in rows:
        if not r or "error" in r or min(r["retired"], r["counted"]) <= 0:
            raise ValueError("Census unavailable")
        if not 0 <= r["shufps"] <= r["simd"]["total"] <= r["counted"]:
            raise ValueError("Inconsistent SIMD counters")
        for key in totals:
            totals[key] += r[key]["total"] if key in ("simd", "x87") else r[key]
    return dict(samples=[start, end], **totals)


def read(file):
    return [json.loads(line) for line in Path(file).read_text().splitlines()]
