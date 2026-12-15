from analyze6103 import entries
from cpu63 import Sampler63
from pathlib import Path
import json

ENGINE = Path("build/phase6104/v86/build/wasm32-unknown-unknown/release/v86.wasm")
APPLY = """const w = cpu.wm.exports;
const {targets, slot, value} = globalThis.__trial6104;
if (![4,10,11].includes(slot) || ![0,1].includes(value)) throw Error("invalid trial");
w.set_opstats(+!!targets);
if (targets) {
    w.opstats_reset();
    targets.forEach((entry,i)=>w.rank_target(i,entry));
}
if (w.set_jit_config(slot,value) || w.get_jit_config(slot)!==value ||
    w.get_opstats()!==+!!targets) throw Error("mode readback");
w.jit_clear_cache_js();"""
READ = """async () => {
 const {readCensusSnapshot, summarizeCensus} =
     await import(location.origin+'/src/worker/harness/cmds/census.ts');
 const w = globalThis.preemption.getWasmExports();
 const read = () => {
     const base = readCensusSnapshot();
     base.retiredTotal = globalThis.__read63()[0];
     return [base, ...Array.from({length:10}, (_,i) => ({
         ...base, simd: new Float64Array(base.simd.length),
         opcode: Float64Array.from({length:8192}, (_,j)=>w.rank_count(i,j)),
         addr: Float64Array.from({length:base.addr.length}, (_,j)=>w.rank_count(i,8192+j))
     }))];
 };
 const before = globalThis.__before6104;
 const after = globalThis.__before6104 = read();
 if (!before) return null;
 return after.map((a,i)=>{
     const b = before[i];
     if(i && a.opcode.every((v,k)=>v===b.opcode[k])) return {counted:0};
     const result = summarizeCensus(b, {...a,retiredTotal:b.retiredTotal+((a.retiredTotal-b.retiredTotal)>>>0)});
     if(!result.ok) throw Error(result.refuse);
     const {classes, groups, memory, counted, retired} = result.report;
     if(!memory.crossCheck.ok) throw Error("Memory mismatch");
     return {counted, retired, classes, groups, memory};
 });
}"""


def wrap(attach):
    original = attach.worker63
    attach.engine64 = ENGINE.resolve(strict=True)
    def transform(source):
        marker = "preemptionManager.setFlagLocals(enabled, force);"
        body = original(source)
        if body.count(marker) != 1:
            raise ValueError("Unsupported mode setter")
        return body.replace(marker, APPLY)
    attach.worker63 = transform
    return attach


def switch(worker, slot, value, targets=None):
    worker.evaluate("""async opts => {
        globalThis.__before6104 = null;
        globalThis.__trial6104 = opts;
        await globalThis.__flags63({enabled:false,force:true});
        delete globalThis.__trial6104;
    }""", dict(slot=slot, value=value, targets=targets))


class Trial:
    def __init__(self, capture):
        self.cap = capture
        self.profiler = None
        self.armed = False

    def sample(self, page, n, action=None):
        worker = self.cap.worker
        folder = self.cap.folder
        if action == "profile":
            self.profiler = self.profiler or Sampler63(page, folder)
            self.profiler.command(page, "start")
        elif action == "rank":
            counts, stats = entries(self.profiler.command(page, "stop")["profile"])
            leaders = counts.most_common(10)
            if len(leaders) != 10:
                raise ValueError("Insufficient entries")
            self.targets = [k for k, _ in leaders]
            switch(worker, 10, 0, self.targets)
            self.armed = True
            self.start = n
            with (folder/"leaders.jsonl").open("a") as out:
                print(json.dumps([n,stats,[v for _,v in leaders]]),file=out)
        elif action == "paired":
            counts, stats = entries(self.profiler.command(page, "stop")["profile"])
            with (folder/"paired.jsonl").open("a") as out:
                print(json.dumps([n,stats,[counts[k] for k in self.targets]]),file=out)
        elif action:
            slot, value = action
            switch(worker, slot, value)
            self.armed = False
        if n % 4 == 0:
            config = worker.evaluate("""() => {
                const w = globalThis.preemption.getWasmExports();
                return [w.get_opstats(), ...[4,10,11].map(i=>w.get_jit_config(i))];
            }""")
            with (folder/"modes.jsonl").open("a") as out:
                print(json.dumps([n,config]),file=out)
            if self.armed and n >= self.start+8:
                rows = worker.evaluate(READ)
                if rows:
                    with (folder/"ranks.jsonl").open("a") as out:
                        print(json.dumps([n,rows]),file=out)
