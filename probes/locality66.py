"""Session-only x87 and PUSH32 experiments in independent windows."""
import json
if __package__:
    from .cpu63 import Capture, transform
else:
    from cpu63 import Capture, transform


class LocalityCapture(Capture):
    slot = 10

    def wrap(self, setup):
        if (self.folder / "locality.jsonl").exists():
            raise ValueError("Use a fresh locality folder")
        attach = super().wrap(setup)
        attach.worker63 = lambda body: transform(body, locality=True)
        return attach

    def mark(self, n):
        if (self.folder/"flags").exists():
            self.worker.evaluate("i => { globalThis.__slot66 = i; }", self.slot)
        super().mark(n)
        row = self.worker.evaluate("""() => {
            const w = globalThis.preemption.getWasmExports();
            if (!w.get_dispatch_stats()) return null;
            return [w.get_jit_config(10), w.get_jit_config(11),
                    ...[0,13,14,15,16,17].map(i=>Number(w.profiler_dispatch_stat_get(i)))];
        }""")
        if row:
            with (self.folder/"locality.jsonl").open("a", encoding="utf8") as out:
                print(json.dumps([n, *row]), file=out)

    def schedule(self, sample, start, slot):
        """Call just before mark() on four-sample boundaries, one slot per 120 samples."""
        if start % 4 or slot not in (10, 11):
            raise ValueError("Unexpected boundary or slot")
        offset = sample-start
        if offset not in range(0,120,20):
            return
        order = "0110" if slot == 10 else "1001"
        index = offset//20
        self.slot = slot
        with (self.folder/"flags").open("x", encoding="ascii") as out:
            out.write(order[index] if index < 4 else "reset"+order[index-4])
