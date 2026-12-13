const assert=require("node:assert/strict");
const fs=require("node:fs");

async function observe(page){
    await page.route("**/filesystem/vfs.ts*",async route=>{
        const response=await route.fetch();
        const src=await response.text();
        const anchor="const data = this.romArchive.readEntryRangeSync(entry, handle.position, want, sequential);";
        const patched=anchor.replace("sequential);","sequential, scratch);");
        const target=src.includes(patched)?patched:anchor;
        const body=src.replace(target,target+`
            if(length===524288 && globalThis.trace415){
                const stats=globalThis.io416??={source:this.romArchive.source?.constructor.name,
                    compressed:!!entry.blocks,reads:0,standalone:0,reused:0};
                stats.reads++;
                if(data?.buffer===this.readScratch416?.buffer && data)stats.reused++;
                else if(data?.buffer.byteLength===length)stats.standalone++;
            }`);
        await route.fulfill({response,body});
    });
}

async function begin(cdp,worker){
    const events=[];
    cdp.on("Tracing.dataCollected",({value})=>{
        for(const e of value){
            if(e.name==="start416" || (e.dur>=1000 && /GC|Wasm|Compile|Shader|V8\.Execute/.test(e.name))){
                events.push({name:e.name,t:e.ts,d:e.dur,tid:e.tid,pid:e.pid});
            }
        }
    });
    await cdp.send("Tracing.start",{categories:"v8,blink.user_timing,disabled-by-default-v8.gc",transferMode:"ReportEvents"});
    const mark=await worker.evaluate(()=>performance.mark("start416").startTime);
    return async dir=>{
        const info=await worker.evaluate(()=>({io:self.io416,first:self.trace415[0]}));
        const done=new Promise(resolve=>cdp.once("Tracing.tracingComplete",resolve));
        await cdp.send("Tracing.end");
        await done;
        const anchor=events.find(e=>e.name==="start416");
        assert(anchor,"worker clock sync missing");
        const origin=anchor.t+(info.first-mark)*1000;
        const log=events.filter(e=>e.pid===anchor.pid && e.tid===anchor.tid && e.d)
            .map(e=>[e.name,Math.round(e.t-origin),e.d]);
        fs.writeFileSync(dir+"/events.json",JSON.stringify({io:info.io,log}));
    };
}
module.exports={observe,begin};
