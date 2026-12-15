"""Opt-in session-only AOT replay for the local compatibility harness."""
from pathlib import Path
import json

OP = Path(__file__).with_name("aot611.js").read_text(encoding="utf8")
HOOK = "globalThis.__answer611=await globalThis.__op611(cpu.wm.exports);"


def wrap(attach):
    original = attach.worker63

    def transform(source):
        body = original(source)
        marker = "preemptionManager.setFlagLocals(enabled, force);"
        if body.count(marker) != 1:
            raise ValueError("Missing paused worker hook")
        return body.replace(marker, HOOK)

    attach.worker63 = transform
    return attach


def sample(capture, n, actions):
    if n % 4:
        return
    action = actions.get(n, "status")
    counters = capture.worker.evaluate("globalThis.__jit6102()")
    result = capture.worker.evaluate(OP, action)
    with (capture.folder / "aot.jsonl").open("a") as out:
        print(json.dumps([n,result]),file=out)

    with (capture.folder / "jit.jsonl").open("a") as out:
        print(json.dumps([n,counters]),file=out)


def attach_counters(worker):
    worker.evaluate(Path(__file__).with_name("jit6102.js").read_text(encoding="utf8"))


def run(root, setup, actions, *, port=5276, preview=None, seconds=900):
    import match520
    from scheduler68 import SchedulerCapture
    folder = Path("build") / f"match-{port}"
    if any((folder / name).exists() for name in ("aot.jsonl","jit.jsonl","ticks.jsonl")):
        raise ValueError("Choose a fresh measurement folder")
    if any(n % 4 or action not in ("record","prepare","jit","hybrid","reject")
           for n,action in actions.items()):
        raise ValueError("Invalid action or sample boundary")
    capture = SchedulerCapture(folder)

    def install(worker):
        setup(worker)
        attach_counters(worker)

    def observe(image, n):
        if n % 4 == 0:
            capture.mark(n)
        if preview:
            preview(image,n)

    return match520.run(root, wrap(capture.wrap(install)), port=port, seconds=seconds,
                        visible=False, preview=observe,
                        on_page=lambda page,n: sample(capture,n,actions))
