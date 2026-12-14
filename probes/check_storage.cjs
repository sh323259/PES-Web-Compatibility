// SPDX-License-Identifier: MIT
// Synthetic local data only. Server must be launched with BS_WGB_ROOTS pointing at build/io43.
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const deps=require("node:module").createRequire(path.resolve(process.argv[2]||".","package.json"));
const {chromium}=deps("playwright-core"), {PNG}=deps("pngjs");
const origin="http://127.0.0.1:5174";
const name=process.argv.includes("--large")?"large":"small";
const root=path.resolve("build/io43");
const bundle=path.join(root,name+".wgb");
const link="/__wgb/?path="+encodeURIComponent(bundle);
const expected=Array(10).fill("ok");

async function frame(page,label,fixtureName=name) {
    const deadline=Date.now()+60000;
    let previous,shot;
    while(Date.now()<deadline) {
        await page.waitForTimeout(250);
        const box=await page.locator("canvas").first().boundingBox();
        if(!box||box.width<200) continue;
        shot=await page.screenshot({clip:box});
        const {data,width,height}=PNG.sync.read(shot);
        const codes=Array.from({length:10},(_,i)=>{
            const index=4*(Math.floor(width*(i+.5)/10)+width*Math.floor(height/2));
            const color=data.subarray(index,index+3).toString("hex");
            return ({d63447:"fail","20bc80":"ok",ffa028:"saved"})[color];
        });
        if(codes.every(Boolean)&&codes.join()===previous) {
            fs.writeFileSync("build/storage-"+fixtureName+"-"+label+".png",shot);
            return codes;
        }
        previous=codes.join();
        if((await page.locator("body").innerText()).includes("PE load failed")) break;
    }
    if(shot) fs.writeFileSync("build/storage-failure.png",shot);
    throw Error("Storage probe did not reach a stable frame");
}
function summarize(ranges) {
    let end=0,uniqueBytes=0,bytes=0;
    for(const [a,b] of [...ranges].sort((x,y)=>x[0]-y[0])) {
        bytes+=b-a;
        uniqueBytes+=Math.max(0,b-Math.max(a,end));
        end=Math.max(end,b);
    }
    return {requests:ranges.length,bytes,uniqueBytes,overlapBytes:bytes-uniqueBytes,
        maxEnd:end,largest:Math.max(...ranges.map(([a,b])=>b-a))};
}

async function run() {
    const fixture=JSON.parse(fs.readFileSync(path.join(root,name+".json"),"utf8"));
    assert.equal(fs.statSync(bundle).size,fixture.bytes);
    const browser=await chromium.launch({channel:"msedge",headless:true});
    const report={edge:browser.version(),fixture};
    const context=await browser.newContext({viewport:{width:960,height:720}});
    let ranges=[], problems=[];
    try {
        await context.route("**/*",route=>{
            const req=route.request();
            if(!req.url().startsWith(origin+"/")) return route.abort();
            if(req.url().includes("/__wgb/")&&req.method()==="GET"&&!req.headers().range) {
                problems.push("Unbounded GET");
                return route.abort();
            }
            return route.continue();
        });
        context.on("response",r=>{
            if(!r.url().includes("/__wgb/")||r.request().method()!=="GET") return;
            const m=/^bytes (\d+)-(\d+)\/(\d+)$/.exec(r.headers()["content-range"]);
            if(r.status()!==206||!m||Number(m[3])!==fixture.bytes) problems.push("Invalid range "+r.status());
            else ranges.push([+m[1],+m[2]+1]);
        });
        for(const label of ["first","reopen"]) {
            ranges=[];
            const page=await context.newPage();
            page.on("console",m=>{
                if(/PE load failed|fatal|uncaught|load error|bundle failed|failed to load bundle|failed to fetch|range error/i.test(m.text()))
                    console.log(m.text().slice(0,240));
            });
            await page.addInitScript({path: require.resolve("./free_cursor.js")});
            await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
            await page.waitForFunction(()=>typeof window.loadApp==="function"&&!!window.worker);
            const before=await page.evaluate(()=>navigator.storage.estimate());
            const start=performance.now();
            await page.evaluate(url=>window.loadApp(url),link);
            const checks=await frame(page,label);
            const readyMs=Math.round(performance.now()-start);
            await page.waitForTimeout(1500);
            const storage=await page.evaluate(()=>navigator.storage.estimate());
            const stats={checks,readyMs,before,storage,io:summarize(ranges)};
            report[label]=stats;
            console.log(label,stats,problems.slice(0,4));
            if(label==="first" && process.argv.includes("--memory")) {
                stats.pageBytes=await page.evaluate(async()=>typeof performance.measureUserAgentSpecificMemory==="function"
                    ? (await performance.measureUserAgentSpecificMemory()).bytes:null);
                console.log("pageBytes",stats.pageBytes);
            }
            await page.close();
        }
        assert.deepEqual(problems,[]);
        assert.deepEqual(report.first.checks,expected);
        const saved=[...expected]; saved[7]="saved";
        assert.deepEqual(report.reopen.checks,saved);
        for(const x of [report.first,report.reopen]) {
            assert.equal(x.io.maxEnd,fixture.bytes);
            if(name==="large") assert.ok(x.io.bytes<fixture.bytes/10);
        }
    } finally {
        fs.writeFileSync("build/storage-"+name+".json",JSON.stringify(report,null,2));
        await browser.close();
    }
}
module.exports={frame,summarize};
if(require.main===module) run().catch(e=>{console.error(e);process.exitCode=1});
