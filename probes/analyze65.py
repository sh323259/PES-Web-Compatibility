"""Keep FPS windows separate from dispatch telemetry."""
import json
from pathlib import Path

if __package__:
    from .analyze63 import measure
    from .chain65 import COUNTERS
else:
    from analyze63 import measure
    from chain65 import COUNTERS


def timing(ticks, start, end):
    result = measure(ticks, start, end)
    for batch in ticks:
        if start < batch["sample"] <= end:
            if any(len(f) != 11 or f[9:] != [0, 1] for f in batch["frames"]):
                raise ValueError("Expected stats off and dynamic chaining on")
    result["chain"] = result.pop("flags")
    return result


def dispatch(rows, start, end):
    selected = [r for r in rows if start <= r["sample"] <= end]
    if (start >= end or start % 4 or end % 4 or
            [r["sample"] for r in selected] != list(range(start, end + 1, 4)) or
            len({r["mode"] for r in selected}) != 1):
        raise ValueError("Incomplete or mixed dispatch window")
    if any(b[k] < a[k] for a, b in zip(selected, selected[1:]) for k in COUNTERS):
        raise ValueError("Counter reset")
    first, last = selected[0], selected[-1]
    d = {k: last[k] - first[k] for k in COUNTERS}
    if not d["blocks"] or (not first["mode"] and d["edges"]):
        raise ValueError("Missing or unexpected block execution")
    def pct(n, total):
        return round(100*n/total, 3) if total else None
    return dict(samples=[start, end], chain=first["mode"], **d,
                staticSuccessPct=pct(d["edges"], d["edges"]+d["chainable"]) if first["mode"] else None,
                dynamicSuccessPct=pct(d["dynamicHit"], d["dynamicHit"]+d["dynamicMiss"]),
                reentriesPerK=round(1000*d["reentry"]/d["blocks"], 3))


def pooled(rows, mode):
    subset = [r for r in rows if r["chain"] == mode]
    if not subset:
        raise ValueError("Missing comparison mode")
    return round(1000*sum(r["intervals"] for r in subset)/sum(r["ms"] for r in subset), 3)


def read(folder, name):
    return [json.loads(line) for line in (Path(folder)/(name+".jsonl")).read_text().splitlines()]
