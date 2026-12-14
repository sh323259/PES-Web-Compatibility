"""Optional SIMD emitter. Only the local development browser sees this build."""
import json
from pathlib import Path
if __package__:
    from .cpu63 import Capture, transform, run as run_cpu
else:
    from cpu63 import Capture, transform, run as run_cpu

ENGINE = Path("build/phase64/v86/build/wasm32-unknown-unknown/release/v86.wasm")
# Short adjacent snapshots, with at most one wrap of the guest instruction counter.
SNAPSHOT = """
async () => {
 const {readCensusSnapshot,summarizeCensus}=await import(location.origin+'/src/worker/harness/cmds/census.ts');
 const after=readCensusSnapshot(), before=globalThis.__snap64;
 after.retiredTotal=globalThis.__read63()[0];
 globalThis.__snap64=after;
 if(!before)return null;
 const result=summarizeCensus(before,{...after,retiredTotal:before.retiredTotal+((after.retiredTotal-before.retiredTotal)>>>0)});
 if(!result.ok)return {error:result.refuse};
 const {counted,retired,coveragePct,classes,groups,simd,x87}=result.report;
 return {counted,retired,coveragePct,classes,groups,simd,x87,shufps:after.simd[198]-before.simd[198]};
}
"""


class SimdCapture(Capture):
    census = False

    def wrap(self, setup):
        attach = super().wrap(setup)
        attach.engine64 = ENGINE.resolve(strict=True)
        attach.worker63 = lambda body: transform(body, shuffle=True, census=self.census)
        return attach


class CensusCapture(SimdCapture):
    """Arm once via flags. Collect separately from FPS measurements."""
    census = True
    armed = False

    def mark(self, n):
        control = (self.folder / "flags").exists()
        if control and self.armed:
            raise ValueError("Start another session before resetting counters")
        super().mark(n)
        if control:
            self.armed = True
            return
        if self.armed:
            row = self.worker.evaluate(SNAPSHOT)
            with (self.folder / "census.jsonl").open("a", encoding="utf8") as out:
                print(json.dumps([n, row]), file=out)


def run(root, setup, *, census=False, **kwargs):
    return run_cpu(root, setup, capture_type=CensusCapture if census else SimdCapture, **kwargs)
