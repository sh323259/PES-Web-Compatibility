"""Local development probe for emulator/renderer overlap and batch ownership."""
import json
if __package__:
    from .cpu63 import Capture, transform
else:
    from cpu63 import Capture, transform


def instrument(source):
    body = transform(source)
    for key, extra in [('v86Inner["tick_hooks_before"] = () => {','globalThis.__begin610?.();'),
                       ('v86Inner["tick_hooks_after"] = (t) => {','globalThis.__end610?.();')]:
        if body.count(key) != 1:
            raise ValueError("Unexpected tick hooks")
        body = body.replace(key, key+extra)
    return body


TRACE = """async () => {
 const {getD3D9RenderClient} = await import(location.origin+'/src/worker/render/d3d9-render-client.ts');
 const times=new Float64Array(8192);
 let pos=0, begin=0;
 const now=()=>performance.timeOrigin+performance.now();
 const totals={samples:0, overlap:0, replayMs:0, overlapMs:0, errors:0};
 globalThis.__begin610=()=>{begin=now()};
 globalThis.__end610=()=>{
    times[pos]=begin;times[pos+1]=now();pos=(pos+2)&8191;
 };
 globalThis.__trace610=([a,b,unknown,thrown,bad])=>{
    totals.samples++;
    totals.errors+=unknown+thrown+Number(bad>=0);
    totals.replayMs+=b-a;
    let overlap=0;
    for(let i=2;i<=8192;i+=2){
        const j=(pos-i)&8191;
        if(times[j+1]<=a)break;
        overlap+=Math.max(0,Math.min(b,times[j+1])-Math.max(a,times[j]));
    }
    if(overlap>0)totals.overlap++;
    totals.overlapMs+=overlap;
 };
 globalThis.__read610=()=>{
    const c=getD3D9RenderClient();
    return c?{...totals,...c.counters,swap:c.exchangeStats,failed:!!c.lastError,
              mode:!!globalThis.__exchange610}:null;
 };
}"""


class ParallelCapture(Capture):
    def wrap(self, setup):
        def prepare(worker):
            if setup:
                setup(worker)
            worker.evaluate(TRACE)
        attach = super().wrap(prepare)
        attach.worker63 = instrument
        return attach

    def mark(self, n):
        super().mark(n)
        row = self.worker.evaluate("()=>globalThis.__read610()")
        with (self.folder/"parallel.jsonl").open("a", encoding="utf8") as out:
            print(json.dumps([n,row]),file=out)

    def exchange(self, enabled):
        self.worker.evaluate("v=>{globalThis.__exchange610=v}",bool(enabled))
