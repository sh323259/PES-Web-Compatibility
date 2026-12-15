"""Session-only JIT option switches, always with a cold cache."""
import json
from check6105 import ENGINE

APPLY = """const w=cpu.wm.exports; w.trial_mode(globalThis.__mode5);w.jit_clear_cache_js();if(w.trial_status(0)!==globalThis.__mode5)throw Error("mode");"""


def wrap(attach):
    original = attach.worker63
    attach.engine64 = ENGINE.resolve(strict=True)
    def transform(source):
        body = original(source)
        marker = "preemptionManager.setFlagLocals(enabled, force);"
        if body.count(marker) != 1:
            raise ValueError("Unexpected worker")
        return body.replace(marker, APPLY)
    attach.worker63 = transform
    return attach


def sample(cap, n, mode):
    if mode is not None:
        if mode not in range(4):
            raise ValueError("Invalid mode")
        cap.worker.evaluate("""async value=>{
            globalThis.__mode5=value;
            await globalThis.__flags63({enabled:false,force:true});
        }""", mode)
    row = cap.worker.evaluate("""()=>{
        const w=globalThis.preemption.getWasmExports();
        return [w.trial_status(0), w.trial_status(1), w.trial_status(2),
                w.get_relaxed_fpu(),w.get_jit_config(10),w.get_jit_config(31)];
    }""")
    with (cap.folder/"modes.jsonl").open("a") as out:
        print(json.dumps([n,row]),file=out)
