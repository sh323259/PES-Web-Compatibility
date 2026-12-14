// SPDX-License-Identifier: MIT
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const {chromium,PNG,origin,instruments}=require("./check_services.cjs");
const {decode}=require("./check_integration411.cjs");
const {renderer}=require("./renderer.cjs");
const seconds=Number(process.argv[3]||3600);
assert(Number.isInteger(seconds)&&seconds>=10&&seconds<=3600);
const mask=process.argv[4]===undefined ? null : Number(process.argv[4]);
assert(mask===null || [0,1,2,3,4,5,6,7].includes(mask));
const load=mask!==null;
const bundle=process.argv[5],flags=process.argv[6]==="flags";
if(bundle)assert(load && /^(start416-[3567]|cpu414-(0|300|750|1500)-(1|16)|paced414-[27]|load413-[47])$/.test(bundle));
const mode=process.argv[7];
const startup=bundle?.startsWith("start416-");
const reuse=startup && process.argv[8]==="reuse";
const delay417=process.argv[9]===undefined?undefined:Number(process.argv[9]);
const phase417=delay417!==undefined;
const detailed=phase417 && process.argv[10]==="stages";
const policy417=phase417?(process.argv[11]||"base"):undefined;
const local417=policy417==="local";
const stages=require("./stages417.cjs");
if(phase417)assert(startup && [0,37,60].includes(delay417) &&
    ["base","local","park","limit","both"].includes(policy417));
const probe=require("./startup416.cjs");
if(startup)assert(bundle==="start416-"+mask && ["detail","quiet","plain"].includes(mode));
const soak=startup||mode==="trace"||mode==="control";
if(soak&&!startup)assert(mask===7 && ["load413-7","paced414-7"].includes(bundle));
const timing=require("./timing415.cjs");
const base=phase417?"build/phase417":startup?"build/phase416":soak?"build/phase415":bundle?"build/phase414":load?"build/phase413":"build/phase412";
fs.mkdirSync(base,{recursive:true});
const dir=fs.mkdtempSync(base+"/run-");
console.log(dir);
const report={policy417,local417,detailed,delay417,reuse,mode,bundle,flags,seconds,mask,started:new Date(),milestones:[],events:[],samples:[]};
const save=()=>fs.writeFileSync(dir+"/report.json",JSON.stringify(report));
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const now=()=>Math.round(performance.now());
let context,page,canvas,cdp,started,prev,frames=0,generation=0,exited,boot=0;
async function launch(){
    context=await chromium.launchPersistentContext(path.resolve(dir,"profile"),{
        channel:"msedge",headless:true,viewport:{width:960,height:720},args:["--no-first-run"]});
    const browser=context.browser();
    report.edge=browser.version();
    cdp=await browser.newBrowserCDPSession();
    page=context.pages()[0]||await context.newPage();
    page.setDefaultTimeout(7000);
    await page.route("**/*",r=>r.request().url().startsWith(origin+"/")?r.continue():r.abort());
    if(!boot && detailed)await stages.hook(page);
    else if(!boot && (mode==="trace" || startup))await timing.instrument(page);
    if(!boot && startup && mode!=="plain")await probe.observe(page);
    await page.addInitScript(instruments);
    await page.exposeFunction("note412",e=>{
        report.events.push({boot,ms:now(),...e});
        if(e.type==="process_exit"||e.type==="error") exited=e;
    });
    await page.addInitScript({path: require.resolve("./free_cursor.js")});
    await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded",timeout:30000});
    await page.waitForFunction(()=>window.worker&&typeof window.loadApp==="function",null,{timeout:30000});
    if(bundle){
        await page.waitForFunction(()=>!!window.__BS__?.harness);
        await pause(600);
        await page.evaluate(async enable=>{
            const h=window.__BS__.harness;
            for(let i=0;i<30;i++){
                const c=await h.dbgCall("jitConfig");
                if(c.jitDisabled===0){
                    if(enable)await h.dbgCall("flagLocals",true);
                    return;
                }
                await new Promise(r=>setTimeout(r,100));
            }
            throw Error("JIT unavailable");
        },flags);
        await verifyJit();
        if(startup){
            const worker=page.workers().find(w=>w.url().includes("emulator.worker"));
            assert(worker);
            await worker.evaluate(({reuse,local417,policy417})=>{
                self.__readScratch416=reuse;
                if(local417)self.__d3d9SplitWorker=false;
                if(["park","both"].includes(policy417))self.__parkIdle417=true;
                if(["limit","both"].includes(policy417))self.__limitRepaint417=true;
            },{reuse,local417,policy417});
        }
    }
    await page.mouse.click(480,360);
    await page.evaluate(url=>{
        window.pad.connected=false;
        document.addEventListener("visibilitychange",()=>window.note412({type:document.visibilityState}));
        window.worker.addEventListener("message",({data:d})=>{
            if(["process_exit","error","first_present"].includes(d?.type))
                window.note412({type:d.type,code:d.exitCode,crashed:!!d.crashed});
        });
        void window.loadApp(url);
    },bundle?"/"+bundle+".wgb":load?"/load413-"+mask+".wgb":"/soak412.wgb");
    canvas=page.locator("canvas").first();
}
async function read(pressed,expected,initial=false){
    const begin=now();
    const wanted=[pressed?"active":"ok",initial?"absent":pressed?"active":"ok",initial?"absent":"ok",boot?"ok":"absent"];
    let last;
    while(now()-begin<(initial?25000:6000)){
        if(exited) throw Error("Early exit "+JSON.stringify(exited));
        await pause(100);
        const box=await canvas.boundingBox();
        if(!box||box.width<100) continue;
        const png=await page.screenshot();
        const s=decode(png,box);
        if(!s) continue;
        const {width,data}=PNG.sync.read(png);
        let gen=0;
        for(let i=0;i<16;i++){
            const x=Math.floor(box.x+box.width*(20+i*40)/640);
            const y=Math.floor(box.y+box.height*438/480);
            if(data[4*(width*y+x)+1]>150) gen+=1<<i;
        }
        last={...s,gen};
        if(s.bars.join()!==wanted.join()||s.rgb!==(pressed?"ff8020":"2060e0")||gen!==expected||s.frame===prev) continue;
        const sound=await page.evaluate(()=>{
            const m=window.meter;
            if(!m||m.context.state!=="running")return null;
            const a=new Float32Array(m.frequencyBinCount);
            m.getFloatFrequencyData(a);
            const peak=Math.max(...a);
            return {hz:a.indexOf(peak)*m.context.sampleRate/m.fftSize,peak};
        });
        last.sound=sound;
        if(!sound||!(sound.peak>-80&&Math.abs(sound.hz-441)<10)) continue;
        const delta=prev===undefined?0:(s.frame-prev+65536)%65536;
        assert(delta<32768,"unexpected frame reversal");
        frames+=delta;prev=s.frame;
        const row={boot,t:started===undefined?0:now()-started,frames,frame:s.frame,gen,pressed,hz:sound.hz,peak:sound.peak,observeMs:now()-begin};
        if(load && (mask&1)){
            // The left margin lies outside the original triangle.
            const colors=new Map();
            let hash=0;
            for(let y=50;y<409;y+=2)for(let x=1;x<58;x+=2){
                const i=4*(width*Math.floor(box.y+box.height*y/480)+Math.floor(box.x+box.width*x/640));
                const c=data.readUIntBE(i,3);
                colors.set(c,(colors.get(c)||0)+1);
                hash=(Math.imul(hash,31)+c)>>>0;
            }
            for(const c of [0x38e4ce,0xffcc50,0x90732d])
                assert(colors.get(c)>100,"dual texture color missing: "+c.toString(16));
            row.gridHash=hash;
            row.palette=[...colors].sort((a,b)=>b[1]-a[1]).slice(0,5).map(([c,n])=>[c.toString(16),n]);
        }
        report.samples.push(row);
        if(initial||pressed)fs.writeFileSync(dir+"/boot"+boot+(initial?"-initial":"-saved")+".png",png);
        return row;
    }
    throw Error("Progress timeout "+JSON.stringify(last));
}
async function input(){
    await page.evaluate(()=>{window.pad.connected=true;});
    const t=now();
    await page.keyboard.down("Space");
    await page.evaluate(()=>{window.pad.buttons[0]={pressed:true,value:1};});
    const row=await read(true,generation+1);
    row.inputObservedMs=now()-t;
    generation++;
    await page.keyboard.up("Space");
    await page.evaluate(()=>{window.pad.buttons[0]={pressed:false,value:0};});
    await read(false,generation);
}
async function verifyJit(){
    const c=await page.evaluate(()=>window.__BS__.harness.dbgCall("jitConfig"));
    assert.equal(c.jitDisabled,0);
    assert.equal(c.flagLocals,+flags);
    assert.equal(c.x87Locals,0);
    (report.jitChecks??=[]).push(c.flagLocals);
}
async function finish(){
    if(bundle)await verifyJit();
    await page.keyboard.down("Escape");
    for(let i=0;i<80&&!exited;i++) await pause(100);
    assert(exited?.code===0&&!exited.crashed,"exit "+JSON.stringify(exited));
    await context.close();context=null;
}
async function main(){
    await launch();
    await read(false,0,true);
    await input();
    if(load)await pause(2000);
    const trace=(mode==="trace" || startup)?await timing.start(page):null;
    const endStages=detailed?await stages.start(page):null;
    const endEvents=startup && mode!=="plain"?await probe.begin(cdp,trace):null;
    started=now();
    const saveEvery=phase417?(delay417*1000||Infinity):load&&!soak?10000:60000;
    let nextSave=saveEvery,nextMem=0,nextSample=0;
    for(;;){
        await pause(Math.max(0,started+nextSample-now()));
        if(now()-started>=nextSave){
            await input();
            nextSave+=saveEvery;
        }
        if(startup && mode==="quiet" && nextSample===0)await pause(seconds*1000);
        let row=await read(false,generation);
        if(soak && row.t>=nextSave){
            await input();
            nextSave+=saveEvery;
            row=await read(false,generation);
        }
        if(row.t>=nextMem||row.t>=seconds*1000){
            const m=await renderer(cdp);
            row.privateMiB=m.privateBytes/1048576;
            row.renderers=m.ids.length;
            if(bundle){
                row.rendererCPU=m.rendererCPU;
                row.rendererIds=m.ids.slice().sort((a,b)=>a-b);
            }
            nextMem+=startup?1000:soak?15000:bundle && mask===4?1000:load?5000:30000;
        }
        for(const mark of new Set([600,1800,3600,seconds])){
            if(row.t>=mark*1000&&!report.milestones.includes(mark)){
                report.milestones.push(mark);
                console.log("milestone",mark,row);
            }
        }
        save();
        if(row.t>=seconds*1000)break;
        nextSample+=startup?1000:soak?5000:load?1000:5000;
    }
    if(endStages)await endStages(dir,trace);
    if(endEvents)await endEvents(dir);
    if(trace){
        const times=await timing.stop(page,trace);
        fs.writeFileSync(dir+"/timing.json",JSON.stringify(times));
        report.counts=[times.present.length,times.raf.length];
    }
    report.continuous=true;save();
    if(!load){
        const tab=await context.newPage();
        await tab.bringToFront();
        await pause(3000);
        await page.bringToFront();
        await tab.close();
        await read(false,generation);
        await input();
        report.tabCycle=true;save();
    }
    await finish();
    boot=1;exited=null;prev=undefined;
    await launch();
    await read(false,generation,true);
    report.restored=generation;
    await input();
    await finish();
    if(load && mode!=="quiet"){
        const timed=report.samples.filter(r=>!r.boot&&r.t>0&&!r.pressed);
        const first=timed[0],last=timed.at(-1);
        report.rate=1000*(last.frames-first.frames)/(last.t-first.t);
        assert(report.rate>0 && timed.length>=(soak?3:5));
        if(mask&1)assert(new Set(timed.map(r=>r.gridHash)).size>=3,"grid did not move");
    }
    report.pass=true;
}
main().catch(e=>{report.error=e.message.slice(0,400);console.error(e);process.exitCode=1;})
.finally(async()=>{save();if(context)await context.close();console.log("done",report.pass,report.restored);});
