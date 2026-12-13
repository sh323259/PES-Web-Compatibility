// Local-only instrumentation. Export monotonic microseconds on the guest Present time axis.
const assert=require("node:assert/strict");
const fs=require("node:fs");

async function hook(page){
    const routeModule=async (url,transforms)=>page.route(url,async route=>{
        const response=await route.fetch();
        let body=await response.text();
        for(const [anchor,patch] of transforms){
            assert.equal(body.split(anchor).length,2,anchor);
            body=body.replace(anchor,patch);
        }
        await route.fulfill({response,body});
    });
    const timestamp="Math.round((performance.timeOrigin+performance.now())*1000)";
    const log=(key,extra="")=>'globalThis.log417?.push(["'+key+'",'+timestamp+extra+']);';
    const present='const guestSide = this.role !== "render";';
    const gateCall="if (this.splitPresentGate) await this.splitPresentGate();";
    const gate="this.lastActualPresent = performance.now();";
    const submit="this.submitFrame(true);";
    const file="const data = this.romArchive.readEntryRangeSync(entry, handle.position, want, sequential, scratch);";
    const up="return src.slice(vertexDataPtr, vertexDataPtr + bytes);";
    const sleep='exports["Sleep"] = (ctx, mem, args) => {';
    await routeModule("**/d3d9-device.ts*",[
        [present,present+'if(guestSide && globalThis.trace415)globalThis.trace415.push(performance.now());'+log("enter",",this.role")],
        [up,'if(globalThis.log417){globalThis.up417=(globalThis.up417||0)+1;globalThis.bytes417=(globalThis.bytes417||0)+bytes;}'+up],
        [gateCall,gateCall+log("backlog")],[gate,gate+log("permit")],[submit,submit+log("submit")]
    ]);
    await routeModule("**/filesystem/vfs.ts*",[[file,log("read")+file+log("copied",",!!scratch")]]);
    await routeModule("**/kernel32/time/time.ts*",[[sleep,sleep+log("sleep",",args[0]>>>0")]]);
}

async function start(page){
    const targets=[...page.workers(),page];
    for(const t of targets)await t.evaluate(()=>{globalThis.log417=[];});
    await page.evaluate(()=>{
        function tick(){
            if(!window.log417)return;
            window.log417.push(["raf",Math.round((performance.timeOrigin+performance.now())*1000)]);
            requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
    });
    return async (dir,worker)=>{
        const zero=await worker.evaluate(()=>Math.round((performance.timeOrigin+self.trace415[0])*1000));
        const streams=[];
        for(const t of targets){
            const events=JSON.parse(await t.evaluate(()=>{
                const values=globalThis.log417;
                globalThis.log417=null;
                return JSON.stringify(values);
            }));
            for(const row of events)row[1]-=zero;
            const up=await t.evaluate(()=>[globalThis.up417||0,globalThis.bytes417||0]);
            streams.push({up,kind:t===page?"page":t===worker?"guest":"other",events});
        }
        fs.writeFileSync(dir+"/stages.json",JSON.stringify(streams));
    };
}
module.exports={hook,start};
