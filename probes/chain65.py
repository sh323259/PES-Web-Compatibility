"""Opt-in static block chaining. Use 0/1 for timing, reset0/reset1 for counters."""
import json
from pathlib import Path
if __package__:
    from .cpu63 import Capture, transform, run as run_cpu
else:
    from cpu63 import Capture, transform, run as run_cpu

COUNTERS = ("blocks", "reentry", "chainable", "edges", "budget", "miss",
            "dynamicHit", "dynamicMiss", "memo", "dynamicBudget")


class ChainCapture(Capture):
    def wrap(self, setup):
        if (self.folder / "chain.jsonl").exists():
            raise ValueError("Use a new dispatch log")
        attach = super().wrap(setup)
        attach.worker63 = lambda body: transform(body, chain=True)
        return attach

    def mark(self, n):
        super().mark(n)
        data = self.worker.evaluate("""() => {
            const w = globalThis.preemption.getWasmExports();
            if (!w.get_dispatch_stats()) return null;
            return [w.get_jit_config(4), ...[0,1,2,5,6,7,11,12,18,22].map(
                i => Number(w.profiler_dispatch_stat_get(i)))];
        }""")
        if data:
            with (self.folder / "chain.jsonl").open("a", encoding="utf8") as out:
                print(json.dumps(dict(sample=n, mode=data[0], **dict(zip(COUNTERS, data[1:])))), file=out)


def run(root, setup, **kwargs):
    return run_cpu(root, setup, capture_type=ChainCapture, **kwargs)

def schedule(folder, sample, start, order="0110"):
    """Call before mark at every sample once kickoff is stationary."""
    if start % 4 or order not in ("0110", "1001"):
        raise ValueError("Expected a four-sample boundary and ABBA or BAAB")
    modes = {i*24: mode for i, mode in enumerate(order)}
    modes.update({96: "reset"+order[0], 116: "reset"+order[1]})
    option = modes.get(sample-start)
    if option is not None:
        with (Path(folder)/"flags").open("x", encoding="ascii") as out:
            out.write(option)
