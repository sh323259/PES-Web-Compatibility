"""Profile generated entries, then switch to a separate opcode-counting period."""
import json

from analyze6103 import hot, mix
from cpu63 import Sampler63
from scheduler68 import SchedulerCapture
from simd64 import SNAPSHOT


def instrument(source):
    marker = "preemptionManager.setFlagLocals(enabled, force);"
    if source.count(marker) != 1:
        raise ValueError("Unsupported profiling hook")
    return source.replace(marker, """
        const w = cpu.wm.exports;
        w.set_opstats(1);
        w.opstats_reset();
        w.jit_clear_cache_js();
        if (w.get_opstats() !== 1) throw Error("Opcode census disabled");
    """)


class HotCapture(SchedulerCapture):
    def __init__(self, folder, spans, arm):
        super().__init__(folder)
        self.spans = sorted(spans)
        if (len(spans) < 2 or arm % 4 or self.spans[-1][1] >= arm or
                any(a >= b or a % 4 or b % 4 for a, b in spans) or
                any(a[1] >= b[0] for a, b in zip(self.spans, self.spans[1:]))):
            raise ValueError("Use disjoint profiles before arming")
        self.arm = arm
        self.profiles = []
        self.sampler = None

    def wrap(self, setup):
        attach = super().wrap(setup)
        transform = attach.worker63
        attach.worker63 = lambda source: instrument(transform(source))
        return attach

    def sample(self, page, n):
        for a, b in self.spans:
            if n == a:
                self.sampler = self.sampler or Sampler63(page, self.folder)
                self.sampler.command(page, "start")
            if n == b:
                self.profiles.append(self.sampler.command(page, "stop")["profile"])
        if n == self.arm:
            if len(self.profiles) != len(self.spans):
                raise ValueError("Incomplete CPU profiles")
            summary = hot(self.profiles)
            self.profiles.clear()
            with (self.folder / "hot.json").open("x") as out:
                json.dump(dict(spans=self.spans, summary=summary), out)
            self.worker.evaluate("globalThis.__flags63({enabled:false,force:true})")
        if n >= self.arm + 8 and n % 4 == 0:
            row = self.worker.evaluate(SNAPSHOT.replace("classes,groups,simd,x87",
                                                        "classes,groups,simd,x87,memory"))
            if n > self.arm + 8:
                mix([row])
                with (self.folder / "census.jsonl").open("a") as out:
                    print(json.dumps([n, row]), file=out)
