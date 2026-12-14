// SPDX-License-Identifier: MIT
// Local Edge only. CPU seconds come from the dedicated test browser, not system totals.
const {createRequire}=require("node:module");
const {renderer}=require("./renderer.cjs");
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const {stats}=require("./check_coast.cjs");
const deps=createRequire(path.resolve(process.argv[2]||".","package.json"));
const {chromium}=deps("playwright-core");
const origin="http://127.0.0.1:5174";
const label=process.argv[3]||"current";
assert.match(label,/^[a-z0-9-]+$/);
const mode=process.argv[4]||"coast";
assert.ok(["coast","storage"].includes(mode));
const seconds=Number(process.argv[5]||60);
assert.ok(seconds>=10 && seconds<=1800);
const bundle=path.resolve("build/io43/large.wgb");
const sum=(items,key)=>items.reduce((n,x)=>n+x[key],0);
async function measure(cdp,page) {
    const counter=await stats(page);
    return {ms:counter.ms,presents:counter.presents,...await renderer(cdp)};
}
async function run() {
    fs.mkdirSync("build",{recursive:true});
    const browser=await chromium.launch({channel:"msedge",headless:true});
    const cdp=await browser.newBrowserCDPSession();
    try {
        const page=await browser.newPage({viewport:{width:960,height:720}});
        await page.context().route("**/*",route=>{
            const req=route.request();
            if(!req.url().startsWith(origin+"/") ||
                (req.url().includes("/__wgb/")&&req.method()==="GET"&&!req.headers().range)) return route.abort();
            return route.continue();
        });
        await page.addInitScript({path: require.resolve("./free_cursor.js")});
        await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
        await page.waitForFunction(()=>typeof window.loadApp==="function"&&!!window.worker);
        const before=(await cdp.send("SystemInfo.getProcessInfo")).processInfo;
        const start=performance.now();
        await page.evaluate(url=>window.loadApp(url),mode==="storage"?"/__wgb/?path="+encodeURIComponent(bundle):"/coast.exe");
        let first;
        while(performance.now()-start<30000) {
            await page.waitForTimeout(100);
            first=await stats(page).catch(()=>null);
            if(first?.presents>=5) break;
        }
        assert.ok(first?.presents>=5,"no active renderer");
        const readyMs=performance.now()-start;
        const after=(await cdp.send("SystemInfo.getProcessInfo")).processInfo;
        const loadCPU=sum(after,"cpuTime")-sum(before,"cpuTime");
        if(mode==="coast") await page.keyboard.down("m");
        await page.waitForTimeout(3000);
        const samples=[await measure(cdp,page)];
        const clock=performance.now();
        for(let t=5;t<=seconds;t+=5) {
            await page.waitForTimeout(Math.max(0,clock+t*1000-performance.now()));
            const s=await measure(cdp,page);
            assert.ok(s.presents>samples.at(-1).presents,"stalled");
            assert.deepEqual([...s.ids].sort(),[...samples[0].ids].sort(),"renderer set changed");
            samples.push(s);
        }
        const a=samples[0],b=samples.at(-1),count=b.presents-a.presents;
        const summary={readyMs,loadCPU,elapsed:(b.ms-a.ms)/1000,count,
            submitsPerSec:count*1000/(b.ms-a.ms),rendererMsPerSubmit:(b.rendererCPU-a.rendererCPU)*1000/count,
            privateStartMiB:a.privateBytes/1048576,privateEndMiB:b.privateBytes/1048576,
            privateMaxMiB:Math.max(...samples.map(s=>s.privateBytes))/1048576};
        console.log(mode,label,summary);
        const out={edge:browser.version(),mode,label,summary,samples:samples.map(({ids,...s})=>s)};
        fs.writeFileSync("build/perf-"+mode+"-"+label+".json",JSON.stringify(out,null,2));
    } finally {await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1});
