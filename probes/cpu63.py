"""Local opt-in instrumentation for the development worker."""
from collections import Counter
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

if __package__:
    from .sample62 import Sampler
else:
    from sample62 import Sampler


def transform(source, *, shuffle=False, census=False, chain=False, locality=False):
    marker = 'v86Inner["tick_hooks_before"] = () => {'
    if source.count(marker) != 1:
        raise ValueError("Unexpected v86 worker")
    if census and not shuffle:
        raise ValueError("Census requires the experimental engine")
    keep = """
            if (!force && preemptionManager.isFlagLocalsEnabled() === enabled &&
                cpu.wm.exports.get_jit_config(21) === +enabled) {
                preemptionManager.setFlagLocals(enabled);
                return "kept";
            }
    """
    status = "w.get_jit_config(21)"
    update = "cpu.wm.exports.get_jit_config(21)"
    apply = "preemptionManager.setFlagLocals(enabled, force);"
    if shuffle:
        keep = ""
        status = "w.shuffle64_status() & 1, w.shuffle64_status() >>> 1"
        update = "(cpu.wm.exports.shuffle64_status() & 1)"
        apply = ("cpu.wm.exports.shuffle64_set(+enabled); cpu.wm.exports.jit_clear_cache_js();")
        if census:
            apply = "cpu.wm.exports.set_opstats(1);cpu.wm.exports.opstats_reset();" + apply
    if chain:
        if shuffle:
            raise ValueError("Do not combine JIT experiments")
        keep = ""
        update = "cpu.wm.exports.get_jit_config(4)"
        status = "w.get_jit_config(4), w.get_dispatch_stats(), w.get_jit_config(12)"
        apply = """
                const w = cpu.wm.exports;
                if (w.set_jit_config(4, +enabled) !== 0) throw Error("Block chaining");
                w.set_dispatch_stats(+force);
                w.jit_clear_cache_js();
                if (w.get_dispatch_stats() !== +force) throw Error("Dispatch telemetry");
        """
    if locality:
        if chain or shuffle:
            raise ValueError("Use a single experiment")
        keep = ""
        update = "w.get_jit_config(globalThis.__slot66)"
        status = ("w.get_jit_config(10), w.get_jit_config(11), w.get_dispatch_stats(), "
                  "w.get_jit_config(4), w.get_jit_config(31)")
        apply = """
                const w = cpu.wm.exports;
                const slot = globalThis.__slot66;
                if (slot !== 10 && slot !== 11) throw Error("Unexpected locality slot");
                const x = slot === 10 ? +enabled : 0;
                const p = slot === 11 ? +enabled : 1;
                if (w.set_jit_config(10,x) || w.set_jit_config(11,p)) throw Error("Mode change");
                w.set_dispatch_stats(+force);
                w.jit_clear_cache_js();
                if (w.get_dispatch_stats() !== +force || w.get_jit_config(10) !== x ||
                    w.get_jit_config(11) !== p) throw Error("Mode readback");
        """
    hook = """
        globalThis.__flags63 = async ({enabled, force}) => {
            const engine = system.process.v86;
            if (typeof enabled !== "boolean" || isPaused || hostJitMode !== "on" ||
                cpu.wm.exports.get_jit_config(0) !== 0 || !engine.is_running())
                throw Error("JIT mode is unavailable");
            __KEEP__
            pauseEmulator();
            try {
                if (pendingStop) await pendingStop;
                if (engine.is_running() || !isPaused || engine !== system.process.v86)
                    throw Error("Worker failed to park");
                __APPLY__
                if (__UPDATE__ !== +enabled) throw Error("JIT readback");
            } finally {
                resumeEmulator();
            }
            return "reset";
        };
        globalThis.__read63 = () => {
            const s = system.scheduler.roundTripStats;
            const w = cpu.wm.exports;
            return [cpu.instruction_counter[0] >>> 0, s.ticks, s.realSwitch, s.selfReschedule,
                    s.urgentTicks, s.noRunnable, w.get_jit_config(0), __STATUS__];
        };
    """
    hook = (hook.replace("__KEEP__", keep).replace("__APPLY__", apply)
            .replace("__UPDATE__", update).replace("__STATUS__", status))
    return source.replace(marker, hook + marker)


class Capture:
    def __init__(self, folder):
        self.folder = Path(folder)

    def wrap(self, setup):
        def attach(worker):
            self.worker = worker
            (self.folder / "ticks.jsonl").touch(exist_ok=False)
            worker.evaluate("""() => {
                let events = [];
                globalThis.__frame61 = () => {
                    if (events.length < 5000)
                        events.push([performance.now(), ...globalThis.__read63()]);
                };
                globalThis.__drain63 = () => {
                    const prev = events;
                    events = [];
                    return prev;
                };
            }""")
            if setup:
                setup(worker)
        attach.worker63 = transform
        return attach

    def mark(self, n):
        frames = self.worker.evaluate("() => globalThis.__drain63()")
        with (self.folder / "ticks.jsonl").open("a", encoding="utf8") as out:
            print(json.dumps(dict(sample=n, frames=frames)), file=out)

        control = self.folder / "flags"
        if control.exists():
            option = control.read_text(encoding="ascii").strip()
            if option not in ("0", "1", "reset0", "reset1"):
                raise ValueError("Expected 0 or 1")
            control.unlink()
            action = self.worker.evaluate("v => globalThis.__flags63(v)",
                                          dict(enabled=option.endswith("1"), force=option.startswith("reset")))
            with (self.folder / "changes.jsonl").open("a", encoding="utf8") as out:
                print(json.dumps(dict(sample=n, flags=int(option[-1]), action=action)), file=out)


def classify63(profile):
    leaf = Counter(profile["samples"])
    counts = Counter()
    core = Counter()
    for node in profile["nodes"]:
        hits = leaf[node["id"]]
        if not hits:
            continue
        f = node["callFrame"]
        url, name = f["url"], f["functionName"]
        path = urlsplit(url).path
        if path.endswith("/v86.wasm"):
            key = "coreWasm"
            core[name.split("3cpu")[-1][:70]] += hits
        elif url.startswith("wasm:") and re.fullmatch(r"g[0-9a-fA-F]+@t[0-9]+", name):
            key = "jit"
        elif url.startswith("wasm:") or path.endswith(".wasm") or name.startswith("wasm-function"):
            key = "otherWasm"
        elif "v86" in path:
            key = "v86Script"
        elif "/src/worker/" in path:
            key = "workerScript"
        elif name in ("(program)", "(idle)", "(garbage collector)"):
            key = name[1:-1]
        else:
            key = "other"
        counts[key] += hits
    if sum(counts.values()) != len(profile["samples"]):
        raise ValueError("Missing CPU sample")
    return dict(ms=(profile["endTime"]-profile["startTime"])/1000,
                hits=dict(counts), core=core.most_common(10))


class Sampler63(Sampler):
    classify = staticmethod(classify63)


def run(root, setup, *, port=5174, seconds=1500, preview=None, capture_type=Capture):
    """Use probes on PYTHONPATH and pass the existing local setup adapter."""
    import match520
    folder = Path("build") / f"match-{port}"
    if any((folder / name).exists() for name in ("flags", "profile", "changes.jsonl", "cpu.jsonl")):
        raise ValueError("Use a fresh profiling folder")
    capture = capture_type(folder)
    sampler = None

    def on_page(page, sample):
        nonlocal sampler
        if sampler is None and (folder / "profile").exists():
            sampler = Sampler63(page, folder)
        if sampler:
            sampler.mark(page, sample)

    def observe(image, sample):
        if sample % 4 == 0:
            capture.mark(sample)
            if preview:
                preview(image, sample)

    return match520.run(root, capture.wrap(setup), port=port, seconds=seconds, visible=False,
                        preview=observe, on_page=on_page)
