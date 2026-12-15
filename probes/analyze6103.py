"""Aggregate JIT entry concentration and instruction counts without guest identifiers."""
from collections import Counter
from itertools import accumulate
import re
import json
from pathlib import Path

if __package__:
    from .analyze6102 import classify
    from .analyze65 import read
    from .scheduler68 import window
else:
    from analyze6102 import classify
    from analyze65 import read
    from scheduler68 import window


def entries(profile):
    names = {}
    for node in profile["nodes"]:
        frame = node["callFrame"]
        match = re.fullmatch(r"g([0-9a-fA-F]+)@t[0-9]+", frame["functionName"])
        if frame["url"].startswith("wasm:") and match:
            names[node["id"]] = int(match[1], 16)
    counts = Counter(names[x] for x in profile["samples"] if x in names)
    stats = classify(profile)
    if not counts or sum(counts.values()) != stats["hits"].get("generated"):
        raise ValueError("Missing or inconsistent generated samples")
    return counts, stats


def share(n, total):
    return round(n * 100 / total, 3)


def concentration(counts):
    total = sum(counts.values())
    ordered = sorted(counts.values(), reverse=True)
    return dict(distinct=len(counts), generated=total,
                topPct={str(k): share(sum(ordered[:k]), total) for k in (1, 10, 50, 100)},
                halfEntries=next(i for i, n in enumerate(accumulate(ordered), 1) if n*2 >= total))


def hot(profiles):
    parts = [entries(p) for p in profiles]
    if len(parts) < 2:
        raise ValueError("Use multiple separate profiles")
    total = sum((c for c, _ in parts), Counter())
    leaders = [k for k, _ in total.most_common(10)]
    first = [k for k, _ in parts[0][0].most_common(10)]
    return dict(**concentration(total),
                samples=sum(p["samples"] for _, p in parts),
                windows=[dict(**concentration(c), **stats,
                              firstTenPct=share(sum(c[k] for k in first), sum(c.values())))
                         for c, stats in parts],
                topTenHits=[[c[k] for c, _ in parts] for k in leaders])


def mix(rows):
    classes, groups, forms = Counter(), Counter(), Counter()
    retired = counted = memory = 0
    for row in rows:
        if not row or row.get("error") or not row["counted"] or not row["retired"]:
            raise ValueError("Missing census")
        for key, dest in (("classes", classes), ("groups", groups)):
            if sum(x["n"] for x in row[key]) != row["counted"]:
                raise ValueError("Incomplete classes")
            for x in row[key]:
                dest[x["name"]] += x["n"]
        counted += row["counted"]
        retired += row["retired"]
        memory += row["memory"]["ops"]
        for x in row["memory"]["forms"]:
            forms[x["name"]] += x["n"]
    if not counted:
        raise ValueError("No instructions")
    return dict(counted=counted, retired=retired, coveragePct=share(counted, retired),
                classes=dict(classes.most_common()), groups=dict(groups.most_common()),
                memoryOps=memory, addressing=dict(forms.most_common()),
                addressingMatches=sum(forms.values()) == memory)


def report(folder, start, end):
    data = json.loads((Path(folder) / "hot.json").read_text())
    ticks = read(folder, "ticks")
    spans = data["spans"]
    if spans[-1][1] >= start or start % 4 or end % 4:
        raise ValueError("Separate counting and profiling windows")
    data["frames"] = [window(ticks, a, b) for a, b in spans]
    selected = [(n, row) for n, row in read(folder, "census") if start < n <= end]
    if [n for n, _ in selected] != list(range(start+4, end+1, 4)):
        raise ValueError("Missing census interval")
    data["census"] = mix([row for _, row in selected])
    data["census"]["samples"] = [start, end]
    data["census"]["intervals"] = [
        dict(end=n, counted=row["counted"], retired=row["retired"],
             groups={item["name"]: item["n"] for item in row["groups"]})
        for n, row in selected]
    return data


if __name__ == "__main__":
    import sys
    print(json.dumps(report(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])), indent=2))
