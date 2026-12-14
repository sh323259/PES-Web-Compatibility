// SPDX-License-Identifier: MIT
const fs=require("node:fs");
const assert=require("node:assert/strict");
const {instruments,chromium,PNG,origin}=require("./check_services.cjs");
const dir="build/phase411";
const stages=["idle","connected","keyboard","both","pad","released","steady","exit"];
const report={runs:[]};

function decode(png,box) {
    const {data,width}=PNG.sync.read(png);
    function pixel(x,y) {
        const offset=4*(width*Math.floor(box.y+y*box.height/480)+Math.floor(box.x+x*box.width/640));
        return data.subarray(offset,offset+3).toString("hex");
    }
    const colors={"20bc80":"ok","526074":"absent","ffa028":"active","d63447":"fail"};
    const bars=[0,1,2,3].map(i=>colors[pixel(80+i*160,20)]);
    let frame=0;
    for (let i=0;i<16;i++) {
        const v=colors[pixel(20+i*40,462)];
        if (v!=="ok" && v!=="absent") return null;
        if (v==="ok") frame+=1<<i;
    }
    return {bars,frame,rgb:pixel(320,240)};
}

async function cycle(page,index) {
    const run={index,samples:[],events:[],pending:[...stages]};
    report.runs.push(run);
    const started=performance.now();
    const elapsed=()=>Math.round(performance.now()-started);
    await page.addInitScript({path: require.resolve("./free_cursor.js")});
    await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
    await page.waitForFunction(()=>window.worker && typeof window.loadApp==="function");
    await page.mouse.click(480,360);
    await page.evaluate(()=>{
        window.worker.addEventListener("message",({data:d})=>{
            if (["first_present","process_exit","error"].includes(d?.type))
                window.observe411({stage:d.type,code:d.exitCode,crashed:!!d.crashed});
        });
        void window.loadApp("/integration411.wgb");
    });
    const canvas=page.locator("canvas").first();
    for (const phase of stages.slice(0,-1)) {
        if (phase==="connected") await page.evaluate(()=>{window.pad.connected=true;});
        if (phase==="keyboard") await page.keyboard.down("Space");
        if (phase==="both") await page.evaluate(()=>{window.pad.buttons[0]={pressed:true,value:1};});
        if (phase==="pad") await page.keyboard.up("Space");
        if (phase==="released") await page.evaluate(()=>{window.pad.buttons[0]={pressed:false,value:0};});
        const key=phase==="keyboard" || phase==="both";
        const pad=phase==="both" || phase==="pad";
        const bars=[key?"active":"ok",pad?"active":phase==="idle"?"absent":"ok",
            stages.indexOf(phase)>=3?"ok":"absent",index?"ok":"absent"];
        const rgb=key||pad?"ff8020":"2060e0";
        const previous=run.samples.at(-1)?.frame || 0;
        const deadline=performance.now()+(phase==="idle"?20000:7000);
        let sample, png;
        do {
            if (run.events.some(e=>e.stage!=="first_present")) throw Error("Early termination");
            await page.waitForTimeout(250);
            const box=await canvas.boundingBox({timeout:1500});
            if (!box || box.width<100) continue;
            png=await page.screenshot();
            sample=decode(png,box);
            if (!sample || sample.frame<previous+(phase==="steady"?20:1) ||
                sample.rgb!==rgb || sample.bars.join()!==bars.join()) continue;
            const sound=await page.evaluate(()=>{
                const m=window.meter;
                if (!m || m.context.state!=="running") return null;
                const bins=new Float32Array(m.frequencyBinCount);
                m.getFloatFrequencyData(bins);
                const peak=Math.max(...bins);
                return {peak,hz:bins.indexOf(peak)*m.context.sampleRate/m.fftSize};
            });
            sample.sound=sound;
            if (!sound || !(sound.peak > -80 && Math.abs(sound.hz-441)<10)) continue;
            run.samples.push({phase,ms:elapsed(),...sample});
            run.pending.shift();
            console.log(index,phase,sample.frame,sound.hz);
            fs.writeFileSync(dir+"/"+index+"-"+phase+".png",png);
            break;
        } while(performance.now()<deadline);
        if (run.pending[0]===phase) {
            if (png) fs.writeFileSync(dir+"/failure.png",png);
            throw Error("Timeout "+phase+" "+JSON.stringify(sample));
        }
    }
    await page.keyboard.down("Escape");
    for (let n=0;n<50 && !run.events.some(e=>e.stage==="process_exit");n++) await page.waitForTimeout(150);
    await page.keyboard.up("Escape");
    const exit=run.events.find(e=>e.stage==="process_exit");
    assert.ok(run.events.some(e=>e.stage==="first_present"));
    assert.ok(exit && exit.code===0 && !exit.crashed,JSON.stringify(run.events));
    run.pending.shift();
    run.elapsed=elapsed();
    console.log(index,"exit",exit.code);
}

module.exports={decode};
if (require.main===module) (async()=>{
    fs.mkdirSync(dir,{recursive:true});
    const browser=await chromium.launch({channel:"msedge",headless:true});
    report.edge=browser.version();
    try {
        const page=await browser.newPage({viewport:{width:960,height:720}});
        await page.route("**/*",r=>r.request().url().startsWith(origin+"/")?r.continue():r.abort());
        await page.addInitScript(instruments);
        await page.exposeFunction("observe411",e=>report.runs.at(-1).events.push(e));
        await cycle(page,0);
        await page.goto("about:blank");
        await cycle(page,1);
        report.pass=true;
    } catch(e) {
        const r=report.runs.at(-1);
        if (r) r.failed=r.pending.shift();
        console.error(e.message,r?.events);
        report.pass=false;
        process.exitCode=1;
    } finally {
        fs.writeFileSync(dir+"/report.json",JSON.stringify(report,null,2));
        await browser.close();
    }
})().catch(e=>{console.error(e);process.exitCode=1;});
