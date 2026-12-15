"""Align render-worker retirement statistics with the presentation meter."""
if __package__:
    from .analyze63 import measure
else:
    from analyze63 import measure


def render_window(ticks, records, start, end):
    timing = measure(ticks, start, end)
    rows = [(n,r) for n,r in records if start <= n <= end]
    if [n for n,_ in rows] != list(range(start,end+1,4)):
        raise ValueError("Missing snapshots")
    if any(not r or r["failed"] for _,r in rows) or len({r["mode"] for _,r in rows}) != 1:
        raise ValueError("Renderer failed, unavailable or mode changed")
    first = rows[0][1]
    last = rows[-1][1]
    def delta(key, swap=False):
        series = [(r["swap"] if swap else r)[key] for _,r in rows]
        if any(b<a for a,b in zip(series,series[1:])):
            raise ValueError("Renderer counter reset")
        return series[-1]-series[0]
    d = {key:delta(key) for key in ("samples","overlap","batches","bytes","errors",
                                   "backpressureWaits","retiredBatch","replayMs","overlapMs")}
    exchanged = delta("bytes", True)
    count = delta("batches", True)
    if (not d["samples"] or not d["bytes"] or d["samples"]!=d["retiredBatch"] or
            d["overlap"]>d["samples"] or not 0<d["replayMs"] or
            d["overlapMs"]>d["replayMs"] or count>d["batches"] or
            exchanged>d["bytes"] or (not first["mode"] and (exchanged or count))):
        raise ValueError("Inconsistent transport counters")
    if d["errors"]:
        raise ValueError("Replay errors")
    return dict(samples=[start,end], exchange=first["mode"], fps=timing["fps"],
                intervals=timing["intervals"], ms=timing["ms"], p95=timing["p95"],
                exchangedBytes=exchanged, exchangedBatches=count,
                overlapPct=round(100*d["overlapMs"]/d["replayMs"],2),
                copyAvoidedPct=round(100*exchanged/d["bytes"],2),
                transport=d)
