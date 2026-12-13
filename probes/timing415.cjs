const assert=require("node:assert/strict");

// Only in the disposable test context. Observe guest-side D3D9 calls, never the render mirror.
async function instrument(page){
    await page.route("**/d3d9-device.ts*", async route=>{
        const response=await route.fetch();
        const src=await response.text();
        const anchor='const guestSide = this.role !== "render";';
        const body=src.replace(anchor,anchor+
            'if(guestSide && globalThis.trace415)globalThis.trace415.push(performance.now());');
        await route.fulfill({response,body});
    });
}

async function start(page){
    const worker=page.workers().find(w=>w.url().includes("emulator.worker"));
    assert(worker,"emulator worker missing: "+page.workers().map(w=>w.url().split("?")[0]));
    await worker.evaluate(()=>{self.trace415=[];});
    await page.evaluate(()=>{
        const times=window.trace415=[];
        function tick(){
            if(window.trace415!==times)return;
            times.push(performance.now());
            requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
    });
    return worker;
}

async function stop(page,worker){
    const present=JSON.parse(await worker.evaluate(()=>{
        const times=self.trace415;
        self.trace415=null;
        return JSON.stringify(times.map(t=>Math.round(t*1000)));
    }));
    const raf=JSON.parse(await page.evaluate(()=>{
        const times=window.trace415;
        window.trace415=null;
        return JSON.stringify(times.map(t=>Math.round(t*1000)));
    }));
    assert(present.length>10 && raf.length>10,"missing present or RAF: "+[present.length,raf.length]);
    return {present,raf};
}
module.exports={instrument,start,stop};
