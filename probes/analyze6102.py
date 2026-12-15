"""Aggregate worker costs. CPU leaf samples and asynchronous latency are separate."""
from collections import Counter
import json
import re
from urllib.parse import urlsplit

if __package__:
    from .scheduler68 import window
    from .analyze65 import read
else:
    from scheduler68 import window
    from analyze65 import read


def category(frame):
    name, url = frame["functionName"], frame["url"]
    path = urlsplit(url).path
    if path.endswith("/v86.wasm"):
        if "jit_find_cache_entry_for_dynamic_chaining" in name:
            return "dynamicLookup"
        if "cycle_internal" in name:
            return "cycleInternal"
        if any(k in name for k in ("jit_find_cache_entry", "dispatch_state_lookup")):
            return "otherLookup"
        if any(k in name for k in ("codegen_finalize", "jit_find_basic_blocks", "jit_compile", "jit_analyze")):
            return "buildOrPublish"
        return "otherCore"
    if url.startswith("wasm:") and re.fullmatch(r"g[0-9a-fA-F]+@t[0-9]+", name):
        return "generated"
    if url.startswith("wasm:") or path.endswith(".wasm") or name.startswith("wasm-function"):
        return "otherWasm"
    if name in ("(program)", "(idle)", "(garbage collector)"):
        return name[1:-1]
    if "v86" in path:
        return "v86Script"
    return "workerScript" if "/src/worker/" in path else "other"


def classify(profile):
    kinds = {node["id"]: category(node["callFrame"]) for node in profile["nodes"]}
    counts = Counter(kinds[i] for i in profile["samples"])
    if not counts:
        raise ValueError("Empty CPU profile")
    return dict(ms=round((profile["endTime"]-profile["startTime"])/1000, 3),
                samples=sum(counts.values()), hits=dict(counts))


def delta(rows, start, end):
    data = {n: v for n, v in rows}
    result = {k: round(v-data[start][k], 4) for k, v in data[end].items()}
    if any(v < 0 for v in result.values()):
        raise ValueError("Reset JIT counters")
    return result


def summarize(folder, start, end):
    roles = [(n, t, r) for n, t, r in read(folder, "roles") if start <= n <= end]
    rank = [(n, hot) for n, hot in read(folder, "rank") if start < n <= end]
    if ([r[0] for r in roles] != list(range(start, end+1)) or
            [r[0] for r in rank] != list(range(start+1, end+1))):
        raise ValueError("Incomplete thread coverage")
    _, t0, first = roles[0]
    _, t1, last = roles[-1]
    if t1 <= t0 or any(set(r) != set(first) for _, _, r in roles):
        raise ValueError("Worker set or time changed")
    cpu = {k: round(100*(v-first[k])/(t1-t0), 3) for k, v in last.items()}
    return dict(frames=window(read(folder, "ticks"), start, end),
                seconds=round(t1-t0, 3), threadPct=cpu, intervals=len(rank),
                emulatorTop=sum(hot for _, hot in rank),
                jit=delta(read(folder, "jit"), start, end))

# Keep each trace name separate. V8 scopes can nest on the same thread.
WASM_EVENTS = ("wasm.AsyncCompile", "wasm.CompileLazy", "wasm.AsyncInstantiate",
               "wasm.TopTierCompilation", "wasm.ExecuteCompilationUnits")


def wasm_cost(events, pid, emulator):
    result = {}
    for name in WASM_EVENTS:
        rows = [e for e in events if e[0] == name and e[2] == pid and e[3] == "X"]
        timed = [e for e in rows if e[5] is not None]
        result[name] = dict(count=len(rows), timed=len(timed),
                            threads=len({e[1] for e in rows}),
                            emulatorCpuMs=sum(e[5] for e in timed if e[1] == emulator)/1000,
                            otherCpuMs=sum(e[5] for e in timed if e[1] != emulator)/1000)
    return result

def report(folder, start, end):
    out = summarize(folder, start, end)
    for key, file in (("profiles", "profile6102"), ("traces", "wasm6102")):
        out[key] = []
        for a, b, data in read(folder, file):
            if start <= a < b <= end:
                segment = summarize(folder, a, b)
                out[key].append(dict(start=a, end=b, seconds=segment["seconds"],
                                     fps=segment["frames"]["fps"], jit=segment["jit"], data=data))
        if not out[key]:
            raise ValueError("Missing " + key)
    counts = Counter()
    for p in out["profiles"]:
        counts.update(p["data"]["hits"])
    out["leafPct"] = {k: round(100*v/sum(counts.values()), 3) for k, v in counts.items()}
    return out


if __name__ == "__main__":
    import sys
    print(json.dumps(report(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])), indent=2))
