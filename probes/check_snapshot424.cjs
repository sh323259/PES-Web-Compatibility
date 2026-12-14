/* SPDX-License-Identifier: MIT. Local synthetic WGB and disposable browser profile. */
const {chromium}=require("./check_diag49.cjs");
const fs=require("node:fs"),assert=require("node:assert/strict");
const dir="build/snapshot424", origin="http://127.0.0.1:5174";
const addr=Number(fs.readFileSync(dir+"/phase.txt","utf8"));
assert(Number.isSafeInteger(addr) && addr>0);
const defaultHeap=process.argv.includes("--default-heap");
const report={samples:[],defaultHeap};
const integrity=process.argv.includes("--integrity426");
const overlay=integrity || process.argv.includes("--overlay425") ? require("./overlay425.cjs")(rpc,report) : null;
let page,id=0;
function rpc(cmd,...args) {
    return page.evaluate(({id,cmd,args})=>new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(Error(cmd+" timeout")),60000);
        function reply({data:d}) {
            if(d?.type!=="harness_reply"||d.id!==id)return;
            clearTimeout(timer);window.worker.removeEventListener("message",reply);
            if(d.ok)resolve(d.result);else reject(Error(cmd+" "+JSON.stringify(d.error).slice(0,500)));
        }
        window.worker.addEventListener("message",reply);
        window.worker.postMessage({type:"harness_rpc",id,cmd,args,opts:{timeoutMs:55000}});
    }),{cmd,args,id:++id});
}
async function boot(context) {
    page=await context.newPage();
    await page.addInitScript({path: require.resolve("./free_cursor.js")});
    await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
    await page.waitForFunction(()=>!!window.worker && typeof window.loadApp==="function");
    await page.mouse.click(480,360);
    const match=w=>w.url().includes("emulator.worker");
    const worker=page.workers().find(match)||await page.waitForEvent("worker",{predicate:match});
    await worker.evaluate(([normal,fixed])=>{
        if(fixed){
            Object.defineProperty(File.prototype,"lastModified",{get:()=>1700000000000});
            const slice=File.prototype.slice;
            self.read426={count:0,max:0};
            File.prototype.slice=function(...args){
                const part=slice.apply(this,args);
                if(this.name.toLowerCase().includes("large426")){
                    self.read426.count++;
                    self.read426.max=Math.max(self.read426.max,part.size);
                }
                return part;
            };
        }
        self.__savestates=true;if(!normal)self.__noHeapSlab=true;},[defaultHeap,integrity]);
    await page.evaluate(()=>{
        window.worker.addEventListener("message",({data:d})=>{
            if(d?.type==="process_exit")window.exit424={code:d.exitCode,crash:!!d.crashed};
            if(d?.type==="error")window.err424=String(d.message).slice(0,250);
        });
        void window.loadApp("/snapshot424.wgb");
    });
}
const prefix="const s=System.getInstance(),p=s.process,m=p?.getCurrentMemory();";
async function sample(step) {
    for(let i=0;i<180;i++) {
        const err=await page.evaluate(()=>window.exit424||window.err424);
        if(err)throw Error(JSON.stringify(err));
        const x=await rpc("evalWorker",prefix+"if(!m)return null;return {phase:new DataView(m.buffer,m.byteOffset).getUint32("+addr+",true),tls:s.implicitTlsEntries.length,slots:s.scheduler.tlsSlots.size,modules:p.moduleRegistry.getAllModules().length,bytes:p.memory.getMetrics().currentBytes,blocks:p.memory.getMetrics().allocationCount};");
        if(x?.phase===step){console.log(x);report.samples.push(x);return x;}
        await page.waitForTimeout(100);
    }
    throw Error("checkpoint "+step+" timeout "+JSON.stringify(await rpc("savestateLastLoad")));
}
async function advance() {
    await rpc("evalWorker",prefix+"new DataView(m.buffer,m.byteOffset).setUint32("+addr+",0,true);");
}
(async()=>{
    const profile=fs.mkdtempSync(require("node:path").join(require("node:os").tmpdir(),"snapshot424-"));
    let context;
    async function launch(){
        context=await chromium.launchPersistentContext(profile,{channel:"msedge",headless:true});
        report.edge=context.browser().version();
        await context.route("**/*",r=>r.request().url().startsWith(origin+"/")?r.continue():r.abort());
        await boot(context);
    }
    async function cycle(step,afterSave){
        const slot="check424-"+step;
        const start=Date.now();
        const result=await rpc("savestateSave",slot);
        const save={wallMs:Date.now()-start,bytes:result.bytes,chunkBytes:result.chunkBytes,ms:result.ms};
        if(afterSave)await afterSave();
        await rpc("savestateLoadOnNextBoot",slot);
        await context.close();
        const restart=Date.now();
        await launch();
        let load;
        for(let i=0;i<250;i++){
            load=await rpc("savestateLastLoad");
            if(load)break;
            await page.waitForTimeout(100);
        }
        report.cycles.push({save,load,restartMs:Date.now()-restart});
        if(load?.kind!=="restored" || load.name!==slot)throw Error(JSON.stringify(load));
        return sample(step);
    }
    report.cycles=[];
    try {
        await launch();
        let saved,restored,one;
        if (overlay) {
            [saved,restored,one]=await overlay(cycle,sample,advance);
        } else {
            saved=await sample(1);
            restored=await cycle(1);
            await advance();
            one=await sample(2);
            assert.deepEqual(await cycle(2),one);
        }
        await advance();const released=await sample(3);
        await advance();const final=await sample(4);
        await advance();
        await page.waitForFunction(()=>window.exit424);
        report.exit=await page.evaluate(()=>window.exit424);
        assert.deepEqual(report.exit,{code:4240,crash:false});
        assert.equal(saved.tls,1);
        assert.deepEqual(restored,saved);
        assert.equal(one.modules,3);assert.equal(one.tls,1);
        assert.equal(released.modules,1);assert.equal(released.tls,0);
        assert.equal(released.slots,saved.slots-1);
        assert.equal(released.blocks,one.blocks-1);
        assert.equal(released.bytes,one.bytes-16);
        assert.deepEqual(final,{...released,phase:4});
        report.pass=true;
    } finally {
        const output=integrity?"integrity":overlay ? (defaultHeap?"overlay-default":"overlay") : (defaultHeap?"default":"browser");
        fs.writeFileSync(dir+"/"+output+".json",JSON.stringify(report,null,2));
        await context?.close();
        fs.rmSync(profile,{recursive:true,force:true,maxRetries:4});
    }
})().catch(e=>{console.error(e.message);process.exitCode=1;});
