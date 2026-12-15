"""Guard cold-cache timing windows and compare both orders separately."""
if __package__:
    from .analyze6104 import read, select, window
else:
    from analyze6104 import read, select, window

ORDER = [0,1,3,2,2,3,1,0]


def validate(mode, rows):
    for m, lazy, alias, relaxed, cache, pc in rows:
        if [m,relaxed,cache,pc] != [mode,1,0,1]:
            raise ValueError("Unexpected mode")
        if bool(lazy) != bool(m & 1) or bool(alias) != bool(m & 2):
            raise ValueError("Missing or unexpected generated path")


def totals(rows):
    count = sum(r["intervals"] for r in rows)
    span = sum(r["ms"] for r in rows)
    instructions = sum(r["instructions"] for r in rows)
    if not count or not span:
        raise ValueError("Incomplete comparison")
    return dict(fps=round(1000*count/span,4), mips=round(instructions/span/1000,4),
                perFrame=round(instructions/count), intervals=count)


def report(folder, start):
    ticks = read(folder, "ticks")
    modes = read(folder, "modes")
    rows = []
    for i, mode in enumerate(ORDER):
        a = start+20*i+8
        b = a+8
        observed = select(modes,a-4,b)
        validate(mode, observed)
        rows.append(dict(mode=mode,sites=observed[-1][1:3],**window(ticks,a,b)))
    return dict(timing=rows, totals={str(i): totals([r for r in rows if r["mode"]==i])
                                    for i in range(4)})


def session(folder, start):
    result = report(folder, start)
    a = start+176
    validate(3, select(read(folder, "modes"), a-4, a+12))
    result["playCheck"] = dict(mode=3, **window(read(folder,"ticks"), a, a+12))
    return result


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(session(sys.argv[1], int(sys.argv[2])), indent=2))
