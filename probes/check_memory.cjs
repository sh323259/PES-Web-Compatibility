// SPDX-License-Identifier: MIT
// Isolated contexts per RAM profile, fresh pages sharing storage within a profile.
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const deps=require("node:module").createRequire(path.resolve(process.argv[2]||".","package.json"));
const {chromium}=deps("playwright-core");
const {stats}=require("./check_coast.cjs");
const {frame,summarize}=require("./check_storage.cjs");
const {renderer}=require("./renderer.cjs");
const origin="http://127.0.0.1:5174";
const profile=Number(process.argv[3]), cycles=Number(process.argv[4]||3);
assert.ok([768,1024,1536].includes(profile)&&Number.isInteger(cycles)&&cycles>0&&cycles<=30);
const flags=process.env.VITE_BS_CPU46_FLAGS==="1";
const root=path.resolve("build/io45",String(profile));
const hash=buf=>createHash("sha256").update(buf).digest("hex");
const reference=hash(fs.readFileSync("build/coast-base.png"));
async function sample(cdp) {
    const {privateBytes,ids}=await renderer(cdp);
    return {privateMiB:privateBytes/1048576,renderers:ids.length};
}
async function cycle(context,cdp,mode,iteration) {
    const page=await context.newPage(), errors=[], ranges=[];
    const file=path.join(root,"large.wgb"), size=fs.statSync(file).size;
    const url=mode==="coast"?"/coast.exe":"/__wgb/?path="+encodeURIComponent(file);
    page.on("response",r=>{
        if(!r.url().includes("/__wgb/")||r.request().method()!=="GET") return;
        const m=/^bytes (\d+)-(\d+)\/(\d+)$/.exec(r.headers()["content-range"]);
        if(r.status()!==206||!m||+m[3]!==size) errors.push(r.status());
        else ranges.push([+m[1],+m[2]+1]);
    });
    await page.addInitScript({path: require.resolve("./free_cursor.js")});
    await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
    await page.waitForFunction(()=>typeof window.loadApp==="function"&&!!window.worker);
    const start=performance.now();
    await page.evaluate(url=>window.loadApp(url),url);
    const item={mode,iteration};
    if(mode==="large") {
        item.checks=await frame(page,"ram-"+profile+"-"+iteration,"large");
        const expected=Array(10).fill("ok");
        if(iteration>1) expected[7]="saved";
        assert.deepEqual(item.checks,expected);
    } else {
        const canvas=page.locator("canvas").first();
        await canvas.waitFor({state:"visible"});
        for(let i=0;i<50;i++) {
            await page.waitForTimeout(250);
            const box=await canvas.boundingBox();
            if(!box||box.width<500) continue;
            const png=await page.screenshot({clip:box});
            item.sha256=hash(png);
            if(i===49) fs.writeFileSync("build/coast-ram-failure.png",png);
            if(item.sha256===reference) break;
        }
        assert.equal(item.sha256,reference);
    }
    item.readyMs=performance.now()-start;
    const a=await stats(page);
    await page.waitForTimeout(2000);
    const b=await stats(page);
    item.presents=b.presents-a.presents;
    assert.ok(item.presents>0);
    item.active=await sample(cdp);
    const fp=await page.evaluate(()=>window.__BS__.harness.footprint());
    const {wasm,guestDirty,gpu,sab,jsHeap}=fp;
    item.memory={wasm,guestDirty,buffers:gpu.bufferMB,textures:gpu.textureMB,sab:sab.totalMB,jsHeap};
    assert.equal(wasm.guestRamMB,profile);
    if(flags) {
        const cfg=await page.evaluate(()=>window.__BS__.harness.dbgCall("jitConfig"));
        assert.equal(cfg.flagLocals,1);
        assert.equal(cfg.jitDisabled,0);
        item.flagLocals=cfg.flagLocals;
    }
    if(mode==="large") {
        item.io=summarize(ranges);
        assert.equal(item.io.maxEnd,size);
        assert.ok(item.io.bytes<size/10);
    }
    await page.close();
    assert.deepEqual(errors,[]);
    await new Promise(resolve=>setTimeout(resolve,1200));
    item.closed=await sample(cdp);
    console.log(mode,iteration,wasm.guestRamMB,wasm.linearMemoryMB,item.active.privateMiB,item.closed.privateMiB);
    return item;
}
async function run() {
    const browser=await chromium.launch({channel:"msedge",headless:true});
    try {
        const cdp=await browser.newBrowserCDPSession();
        const context=await browser.newContext({viewport:{width:960,height:720}});
        await context.route("**/*",route=>{
            const r=route.request();
            if(!r.url().startsWith(origin+"/")||(r.url().includes("/__wgb/")&&r.method()==="GET"&&!r.headers().range))
                return route.abort();
            return route.continue();
        });
        await context.newPage(); // Keep one empty page throughout, including closed samples.
        const report={edge:browser.version(),profile,cycles,baseline:await sample(cdp),samples:[]};
        report.samples.push(await cycle(context,cdp,"coast",1));
        for(let i=1;i<=cycles;i++) report.samples.push(await cycle(context,cdp,"large",i));
        report.samples.push(report.samples.shift());
        fs.writeFileSync((flags?"build/flags-ram-":"build/ram-")+profile+".json",JSON.stringify(report,null,2));
    } finally {await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1});
