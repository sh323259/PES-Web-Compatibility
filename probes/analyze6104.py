"""Compare anonymous profiles, subsequent instruction counts and uninstrumented runs."""
if __package__:
    from .analyze6103 import share, mix, read, window
else:
    from analyze6103 import share, mix, read, window


def select(rows, start, end):
    selected = [(n, row) for n, row in rows if start < n <= end]
    if not selected or [n for n,_ in selected] != list(range(start+4, end+1, 4)):
        raise ValueError("Missing measurement")
    return [r for _, r in selected]


def ranked(folder, arm, end, start=None):
    profile, hits = next((p, h) for n,p,h in read(folder,"leaders") if n == arm)
    start = arm+8 if start is None else start
    if start < arm+8:
        raise ValueError("Insufficient warmup")
    rows = select(read(folder,"ranks"), start, end)
    if any(len(row)!=11 for row in rows) or len(hits)!=10:
        raise ValueError("Expected ten entry ranks and an overall counter")
    overall = mix([r[0] for r in rows])
    leaders = []
    for rank, count in enumerate(hits, 1):
        nonzero = [r[rank] for r in rows if r[rank]["counted"]]
        item = dict(rank=rank, hits=count, samplePct=share(count,profile["hits"]["generated"]),
                    activeIntervals=len(nonzero))
        if nonzero:
            data = mix(nonzero)
            if not data["addressingMatches"]:
                raise ValueError("Address count mismatch")
            del data["coveragePct"], data["retired"]
            item.update(data, instructionPct=share(data["counted"],overall["counted"]))
        leaders.append(item)
    if sum(x.get("counted",0) for x in leaders) > overall["counted"]:
        raise ValueError("Duplicate assignments")
    return dict(arm=arm, start=start, end=end, profile=profile, overall=overall, leaders=leaders)


def timing(folder, start, slot, order, warm=8, length=8):
    ticks = read(folder,"ticks")
    modes = read(folder,"modes")
    result = []
    for i, value in enumerate(order):
        a = start + i*(warm+length+4) + warm
        b = a + length
        expected = [0,0,0,1]
        expected[{4:1,10:2,11:3}[slot]] = value
        if any(row != expected for row in select(modes, a-4, b)):
            raise ValueError("Wrong counters or runtime flags")
        result.append(dict(value=value, **window(ticks,a,b)))
    return result

def compare(rows):
    groups = {}
    for mode in (0, 1):
        data = [r for r in rows if r["value"] == mode]
        ms = sum(r["ms"] for r in data)
        n = sum(r["intervals"] for r in data)
        instructions = sum(r["instructions"] for r in data)
        if not n or ms <= 0:
            raise ValueError("Empty comparison")
        groups[str(mode)] = dict(fps=round(n*1000/ms, 4),
                                  mips=round(instructions/ms/1000, 4),
                                  perFrame=round(instructions/n))
    return groups


def paired(folder, arm, end):
    result = ranked(folder,arm,end)
    profile, hits = next((p,h) for n,p,h in read(folder,"paired") if n==end)
    if len(hits) != 10 or sum(hits) > profile["hits"]["generated"]:
        raise ValueError("Invalid paired hits")
    result["concurrentProfile"] = profile
    for item, count in zip(result["leaders"], hits):
        item.update(concurrentHits=count,
                    concurrentPct=share(count,profile["hits"]["generated"]))
    return result


def report(folder):
    rows = timing(folder, 208, 10, [0,1,1,0])
    return dict(kickoff=ranked(folder,164,204,184), timing=rows,
                totals=compare(rows), play=ranked(folder,304,328),
                concurrent=paired(folder,368,388))


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(report(sys.argv[1]), indent=2))
