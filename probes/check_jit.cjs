// SPDX-License-Identifier: MIT
// Fresh page/worker for each profile. Never change JIT shape during guest execution.
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const {chromium}=require("node:module").createRequire(path.resolve(process.argv[2]||".","package.json"))("playwright-core");
const origin="http://127.0.0.1:5174";
const modes=["integer","select","memory","float"];
const profiles=["default","flags","x87","both","off"];
function expected(){
    const seed=0x13579bdf;
    let x=seed;
    for(let i=0;i<600000;i++){x^=x<<13;x^=x>>>17;x^=x<<5;x=(x+i)>>>0}
    const answers=[x];x=seed;
    for(let i=0;i<400000;i++) x=(x&128?Math.imul(x,33)^i:(x>>>3)+0x9e3779b9)>>>0;
    answers.push(x);x=seed;
    const cells=Uint32Array.from({length:16384},(_,i)=>i);
    for(let i=0;i<300000;i++){
        const j=x&16383;x=(Math.imul(cells[j]^x,1664525)+1013904223)>>>0;cells[j]=x+i;
    }
    let a=seed&255;
    for(let i=0;i<100000;i++)a=a*.875+(i&255);
    return [...answers,x,Math.trunc(a*65536)];
}
const answers=expected();
const median=a=>[...a].sort((a,b)=>a-b)[Math.floor(a.length/2)];
async function trial(browser,profile){
    const page=await browser.newPage();
    try{
        await page.route("**/*",r=>r.request().url().startsWith(origin+"/")?r.continue():r.abort());
        await page.addInitScript({path: require.resolve("./free_cursor.js")});
        await page.goto(origin+"/?game=dev"+(profile==="off"?"&jit=off":""),{waitUntil:"domcontentloaded"});
        await page.waitForFunction(()=>!!window.__BS__?.harness&&!!window.worker&&!!window.loadApp);
        await page.waitForTimeout(600);
        const config=()=>page.evaluate(()=>window.__BS__.harness.dbgCall("jitConfig"));
        for(let i=0;i<26;i++){
            if((await config()).jitDisabled!==undefined) break;
            await page.waitForTimeout(100);
        }
        const flags=profile==="flags"||profile==="both", x87=profile==="x87"||profile==="both";
        await page.evaluate(async({flags,x87})=>{
            const h=window.__BS__.harness;
            if(flags) await h.dbgCall("flagLocals",true);
            if(x87) await h.dbgCall("x87Locals",true);
        },{flags,x87});
        const cfg=await config();
        assert.equal(cfg.jitDisabled,Number(profile==="off"));
        assert.equal(cfg.flagLocals,+flags);
        assert.equal(cfg.x87Locals,+x87);
        const footprint=()=>page.evaluate(async()=>{const {wasm,jit}=await window.__BS__.harness.footprint();return {wasm,jit}});
        await page.evaluate(()=>window.__BS__.harness.logRing(5000));
        const before=await footprint();
        assert.equal(before.wasm.guestRamMB,1024);
        await page.evaluate(()=>window.loadApp("/cpu46.exe"));
        let logs=[];
        for(let i=0;i<26;i++){
            await page.waitForTimeout(400);
            logs=await page.evaluate(()=>window.__BS__.harness.logs(5000,"CPU46 "));
            if(logs.length>=81)break;
        }
        if(logs.length!==81) console.log(logs.at(-1),await page.evaluate(()=>window.__BS__.harness.logs(6)));
        assert.equal(logs.length,81);
        const wall=logs.map(l=>Number(l.message.match(/wallUs=(\d+)/)[1]));
        const after=await footprint();
        assert.deepEqual(await config(),cfg);
        const rows=logs.map(l=>l.message.match(/CPU46 ([a-f0-9]{8} [a-f0-9]{8} [a-f0-9]{8} [a-f0-9]{8})/)[1].split(" ").map(v=>parseInt(v,16)));
        assert.deepEqual(rows.shift(),[99,0,1000000,0]);
        const samples=modes.map(()=>[]), host=modes.map(()=>[]);
        for(let j=0;j<rows.length;j+=2){
            const [k,i,t,v]=rows[j+1];
            assert.deepEqual(rows[j],[50+k,i,0,0]);
            host[k].push(wall[j+2]-wall[j+1]);
            assert.ok(host[k].at(-1)>0);
            assert.equal(samples[k].length,i);
            assert.equal(v,answers[k],modes[k]);
            assert.ok(t>0&&t<30000000);
            samples[k].push(t);
        }
        assert.ok(samples.every(a=>a.length===10));
        const compiled=after.jit.compiledModules-before.jit.compiledModules;
        assert.ok(profile==="off"?compiled===0:compiled>0);
        const warm=host.map(a=>median(a.slice(3)));
        console.log(profile,compiled,warm);
        return {profile,cfg,before,after,compiled,samples,host,warm};
    } finally {await page.close()}
}
async function run(){
    const browser=await chromium.launch({channel:"msedge",headless:true});
    try{
        const report={edge:browser.version(),modes,answers,trials:[]};
        for(let i=0;i<5;i++){
            for(const p of [...profiles.slice(i%5),...profiles.slice(0,i%5)])
                report.trials.push(await trial(browser,p));
        }
        fs.writeFileSync("build/jit46.json",JSON.stringify(report,null,2));
    }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1});
