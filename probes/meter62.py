"""Session-only worker timing. Use with match520.run and a trusted setup callback."""
import json
from pathlib import Path


class Meter:
    def __init__(self, folder):
        self.path = Path(folder) / "meter.jsonl"
        self.control = Path(folder) / "mode"
        self.mode = "off"
        self.last = 0

    def wrap(self, setup):
        def attach(worker):
            self.path.touch(exist_ok=False)
            self.worker = worker
            worker.evaluate(Path(__file__).with_name("meter62.js").read_text(encoding="utf8"))
            if setup:
                setup(worker)
        attach.profile62 = True
        return attach

    def mark(self, sample):
        if sample % 4:
            return
        command = self.control.read_text(encoding="ascii").strip() if self.control.exists() else ""
        if command:
            self.control.write_text("")
        mode, _, delay = command.partition(":")
        mode = mode or self.mode
        if mode not in ("detail", "base", "off") or not 0 <= int(delay or 0) <= 20000:
            raise ValueError("Unknown mode or duration")
        batch = self.worker.evaluate("m => globalThis.__mode62(m)", mode)
        self.save(batch, sample, False)
        self.mode = mode
        if delay:
            batch = self.worker.evaluate("""ms => new Promise(resolve => setTimeout(
                () => resolve(globalThis.__mode62("base")), ms))""", int(delay))
            self.save(batch, sample, True)
            self.mode = "base"

    def save(self, batch, sample, quiet):
        batch.update(start=self.last, end=sample, quiet=quiet)
        self.last = sample
        with self.path.open("a", encoding="utf8") as stream:
            print(json.dumps(batch, separators=(",", ":")), file=stream)


def run(root, setup, *, port=5174, seconds=1500, preview=None):
    """Use with probes on PYTHONPATH. The local setup callback is supplied separately."""
    import match520
    from sample62 import Sampler

    folder = Path("build") / f"match-{port}"
    meter = Meter(folder)
    profiler = None

    def on_page(page, sample):
        nonlocal profiler
        if profiler is None and (folder / "profile").exists():
            profiler = Sampler(page, folder)
        if profiler:
            profiler.mark(page, sample)

    def observe(image, sample):
        meter.mark(sample)
        if preview:
            preview(image, sample)

    return match520.run(root, meter.wrap(setup), port=port, seconds=seconds,
                        visible=False, preview=observe, on_page=on_page)
