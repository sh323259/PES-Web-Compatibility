"""Opt-in worker timing for the local match520 probe."""
import json
from pathlib import Path


class FrameCapture:
    def __init__(self, folder):
        self.path = Path(folder) / "frames.jsonl"
        self.worker = None

    def attach(self, worker):
        self.path.touch(exist_ok=False)
        self.worker = worker
        worker.evaluate("""() => {
            if (globalThis.__frame61) throw Error("Already recording");
            let events = [], overflow = false, pending = false;
            globalThis.__frame61 = kind => {
                if (events.length < 30000) events.push([kind, performance.now()]);
                else overflow = true;
            };
            const canvas = GPUCanvasContext.prototype;
            const acquire = canvas.getCurrentTexture;
            canvas.getCurrentTexture = function(...args) {
                const texture = acquire.apply(this, args);
                pending = true;
                return texture;
            };
            const queue = GPUQueue.prototype;
            const submit = queue.submit;
            queue.submit = function(...args) {
                const result = submit.apply(this, args);
                if (pending) {
                    pending = false;
                    globalThis.__frame61("submit");
                }
                return result;
            };
            globalThis.__drain61 = () => {
                const batch = {events, overflow, at:performance.now()};
                events = [];
                return batch;
            };
        }""")

    def mark(self, sample):
        batch = self.worker.evaluate("() => globalThis.__drain61()")
        batch["sample"] = sample
        with self.path.open("a", encoding="utf8") as stream:
            print(json.dumps(batch, separators=(",", ":")), file=stream)


def run(root, setup, *, port=5174, seconds=1500, visible=False, preview=None):
    """Run with probes on PYTHONPATH and an existing trusted local setup callback."""
    import match520

    capture = FrameCapture(Path("build") / f"match-{port}")

    def attach(worker):
        capture.attach(worker)
        if setup:
            setup(worker)

    def mark(image, sample):
        if sample % 4 == 0:
            capture.mark(sample)
            if preview:
                preview(image, sample)

    return match520.run(root, attach, port=port, seconds=seconds, visible=visible, preview=mark)
