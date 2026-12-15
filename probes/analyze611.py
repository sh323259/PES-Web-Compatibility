"""Compare same-session warm replay with reset JIT. Export no guest content."""
import json
import sys
if __package__:
    from .analyze6102 import delta
    from .analyze6103 import read, window
else:
    from analyze6102 import delta
    from analyze6103 import read, window


def validate(action, later, mode):
    if action["action"] != mode:
        raise ValueError("Wrong arm")
    initial = action["initial"]
    if initial["entries"] or initial["enteredUnits"]:
        raise ValueError("Nonzero initial entries")
    if mode == "jit":
        if initial["alive"] or later["alive"]:
            raise ValueError("JIT baseline contains replay")
    elif (not action["registered"] or initial["alive"] != action["registered"]
          or not 0 < later["enteredUnits"] <= later["alive"] <= initial["alive"]
          or not later["entries"]):
        raise ValueError("No execution evidence")


def measure(folder, n, mode):
    frames = read(folder,"ticks")
    aot = dict(read(folder,"aot"))
    jit = read(folder,"jit")
    validate(aot[n],aot[n+4],mode)
    result = dict(start=n, reset=aot[n])
    for name, a, b in (("early",n,n+4), ("later",n+4,n+12)):
        result[name] = dict(frame=window(frames,a,b), jit=delta(jit,a,b), live=aot[b])
    return result


def totals(runs, mode, key):
    items = [r[key] for r in runs if r["reset"]["action"] == mode]
    if not items:
        raise ValueError("Missing arm")
    ms = sum(r["frame"]["ms"] for r in items)
    return dict(fps=round(1000*sum(r["frame"]["intervals"] for r in items)/ms,3),
                mips=round(sum(r["frame"]["instructions"] for r in items)/ms/1000,3),
                maxMs=max(r["frame"]["maxMs"] for r in items),
                submitted=sum(r["jit"]["submitted"] for r in items))


def report(folder):
    aot = dict(read(folder,"aot"))
    runs = [measure(folder,180+16*i,m) for i,m in enumerate(["jit","hybrid","hybrid","jit"])]
    if aot[68]["refused"].get("content-mismatch") != 1:
        raise ValueError("Missing refusal")
    validate(aot[244],aot[248],"hybrid")
    play = window(read(folder,"ticks"),252,268)
    return dict(menu={i:aot[i] for i in (32,48,52,56,68,72)},
                followup=dict(frame=window(read(folder,"ticks"),268,296),end=aot[296],
                              jit=delta(read(folder,"jit"),268,296)),
                capture=aot[160], prepare=aot[176], runs=runs,
                totals={k:{m:totals(runs,m,k) for m in ("jit","hybrid")} for k in ("early","later")},
                play=dict(reset=aot[244],start=aot[252],end=aot[268],frame=play,
                          jit=delta(read(folder,"jit"),252,268)))


if __name__ == "__main__":
    print(json.dumps(report(sys.argv[1]),indent=2))
