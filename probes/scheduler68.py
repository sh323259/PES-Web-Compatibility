"""Read-only scheduler counters. Keep all scheduling policy unchanged."""
if __package__:
    from .cpu63 import Capture, transform
    from .analyze63 import measure
else:
    from cpu63 import Capture, transform
    from analyze63 import measure


class SchedulerCapture(Capture):
    def wrap(self, setup):
        attach = super().wrap(setup)
        def instrument(source):
            body = transform(source)
            marker = "w.get_jit_config(21)];"
            if body.count(marker) != 1:
                raise ValueError("Unexpected meter")
            return body.replace(marker, """w.get_jit_config(21),
                system.scheduler.pinStarvationForced, system.scheduler.timerWheel._firedCount,
                system.scheduler.spinLoopMissedWaitCount, s.urgentNoReady,
                system.scheduler.config.minQuantumMs];""")
        attach.worker63 = instrument
        return attach

    def mark(self, n):
        if (self.folder / "flags").exists():
            raise ValueError("Do not change JIT modes during this session")
        super().mark(n)


def window(rows, start, end):
    r = measure(rows, start, end)
    frames = [f for b in rows if start < b["sample"] <= end for f in b["frames"]]
    if any(len(f)!=14 or f[-1]!=16 or not all(isinstance(v,int) for v in f[9:]) for f in frames):
        raise ValueError("Missing counters or changed scheduler policy")
    for i,k in enumerate(("forced", "timers", "missedWait", "urgentNoReady"),9):
        if any(b[i]<a[i] for a,b in zip(frames,frames[1:])):
            raise ValueError("Reset counters")
        r[k]=frames[-1][i]-frames[0][i]
    r["quantumMs"]=frames[0][-1]
    return r
