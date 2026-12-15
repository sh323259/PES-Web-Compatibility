"""Opt-in worker attribution for one Windows Edge renderer. No raw trace export."""
import json
from pathlib import Path
import time

import psutil
from cpu63 import Sampler63
from scheduler68 import SchedulerCapture
from analyze6102 import classify, wasm_cost


def identify(page):
    cdp = page.context.browser.new_browser_cdp_session()
    events, done, names = [], [], []
    cdp.on("Tracing.dataCollected", lambda data: events.extend(data["value"]))
    cdp.on("Tracing.tracingComplete", lambda _: done.append(True))
    try:
        cdp.send("Tracing.start", dict(categories="-*,blink.user_timing", transferMode="ReportEvents"))
        try:
            for i, worker in enumerate(page.workers):
                names.append(worker.url.split("?")[0].split("/")[-1])
                worker.evaluate("i=>{performance.mark('phase6102_'+i)}", i)
        finally:
            cdp.send("Tracing.end")
        for _ in range(100):
            page.wait_for_timeout(25)
            if done:
                break
    finally:
        cdp.detach()
    mapping = {}
    for e in events:
        if e["name"].startswith("phase6102_"):
            i = int(e["name"][10:])
            mapping[f"{names[i]}:{i}"] = (e["pid"], e["tid"])
    if not done or len(mapping) != len(names) or len({p for p, _ in mapping.values()}) != 1:
        raise ValueError("Expected all workers in one renderer")
    return mapping


class RoleCapture(SchedulerCapture):
    def __init__(self, folder, start, profiles, traces):
        super().__init__(folder)
        self.start = start
        self.traces = traces
        self.tracing = None
        spans = sorted([*profiles.items(), *traces.items()])
        if any(a < start or a >= b or a % 4 or b % 4 for a, b in spans) or any(
                a[1] >= b[0] for a, b in zip(spans, spans[1:])):
            raise ValueError("Separate profile and trace windows")
        self.profiles = profiles
        self.previous = {}
        self.active = None
        self.profiler = None

    def wrap(self, setup):
        def attach(worker):
            if setup:
                setup(worker)
            worker.evaluate(Path(__file__).with_name("jit6102.js").read_text(encoding="utf8"))
        return super().wrap(attach)

    def log(self, name, value):
        with (self.folder / (name + ".jsonl")).open("a", encoding="utf8") as out:
            print(json.dumps(value), file=out)

    def sample(self, page, n):
        if n % 4 == 0:
            self.log("jit", [n, self.worker.evaluate("globalThis.__jit6102()")])
        if n < self.start:
            return
        if n == self.start:
            self.mapping = identify(page)
            self.renderer = psutil.Process(next(iter(self.mapping.values()))[0])
            self.emulator, = [tid for name, (_, tid) in self.mapping.items()
                              if name.startswith("emulator.worker.ts:")]
        times = {t.id: t.user_time+t.system_time for t in self.renderer.threads()}
        self.log("roles", [n, time.monotonic(), {k: times[t] for k, (_, t) in self.mapping.items()}])
        if self.previous:
            delta = {t: times[t]-self.previous[t] for t in times.keys() & self.previous.keys()}
            self.log("rank", [n, max(delta, key=delta.get) == self.emulator])
        self.previous = times
        if n in self.profiles:
            if self.active is not None:
                raise ValueError("Overlapping profiles")
            self.profiler = self.profiler or Sampler63(page, self.folder)
            self.profiler.command(page, "start")
            self.active = n
        elif self.active is not None and n == self.profiles[self.active]:
            data = classify(self.profiler.command(page, "stop")["profile"])
            self.log("profile6102", [self.active, n, data])
            self.active = None
        if n in self.traces:
            self.events = []
            self.trace = page.context.browser.new_browser_cdp_session()
            self.trace.on("Tracing.dataCollected", self.collect)
            self.trace.send("Tracing.start", dict(categories="-*,v8.wasm,v8.wasm.detailed",
                                                  transferMode="ReportEvents"))
            self.tracing = n
        elif self.tracing is not None and n == self.traces[self.tracing]:
            done = []
            self.trace.on("Tracing.tracingComplete", lambda _: done.append(True))
            self.trace.send("Tracing.end")
            for _ in range(240):
                page.wait_for_timeout(25)
                if done:
                    break
            self.trace.detach()
            if not done:
                raise ValueError("Incomplete Wasm trace")
            result = wasm_cost(self.events, self.renderer.pid, self.emulator)
            self.log("wasm6102", [self.tracing, n, result])
            self.tracing = None

    def collect(self, data):
        for e in data["value"]:
            if "wasm" in e.get("name", "").lower():
                self.events.append((e["name"], e["tid"], e["pid"], e["ph"],
                                    e.get("dur"), e.get("tdur")))
