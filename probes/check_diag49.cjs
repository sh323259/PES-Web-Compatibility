// SPDX-License-Identifier: MIT
const fs = require("node:fs");
const path = require("node:path");
const {chromium} = require("node:module").createRequire(path.resolve(process.argv[2],"package.json"))("playwright-core");
const origin = "http://127.0.0.1:5174";
const scenarios = { "exit-49":"exit", "fault-49":"crash", "wait-49":"waiting", init48:"present" };
const destination = "build/diag49.json";

async function inspect(browser, name, lifetime=false) {
    const page = await browser.newPage();
    const events = [];
    const result = {name, events, last:"launch", replies:0};
    const start = performance.now();
    const now = () => Math.round(performance.now()-start);
    let lastReply = -Infinity;
    function finish(outcome) {
        if (!result.outcome) Object.assign(result,{outcome, elapsed:now()});
    }
    page.on("crash",()=>finish("page_crash"));
    page.on("pageerror",()=>finish("page_error"));
    try {
        await page.route("**/*",r=>r.request().url().startsWith(origin+"/") ? r.continue() : r.abort());
        await page.addInitScript({path: require.resolve("./free_cursor.js")});
        await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded",timeout:15000});
        await page.waitForFunction(()=>!!window.worker && typeof window.loadApp==="function",null,{timeout:15000});
        await page.mouse.click(480,360);
        const worker = page.workers().find(w=>w.url().includes("emulator.worker")) || await page.waitForEvent("worker",{predicate:w=>w.url().includes("emulator.worker"),timeout:5000});
        await worker.evaluate(enabled=>{self.__startup49=true; if (enabled) self.__lifetime423=0; if (enabled==="control") self.__noHeapSlab=true;},lifetime);
        await page.exposeFunction("record49",e=>{
            if (result.outcome) return;
            if (e.stage==="reply") { result.replies++; lastReply=now(); return; }
            events.push({...e, ms:now()});
            if (["pe_loaded","dll_mapped","first_present"].includes(e.stage) || (result.last==="launch" && e.stage==="bundle_ready")) result.last=e.stage;
            if (e.stage==="first_present") finish("present");
            if (e.stage==="process_exit") finish(e.crashed ? "crash" : e.code===0 ? "exit" : "nonzero_exit");
            if (e.stage==="error") finish("worker_error");
        });
        await page.evaluate(name=>{
            window.worker.addEventListener("message",({data:d})=>{
                if (d?.type==="lifetime423") window.record49({...d,stage:"sample"});
                if (d?.type==="startup49") window.record49({stage:d.stage,dll:d.dll,api:d.api});
                if (d?.type==="loading_progress" && d.phase==="done") window.record49({stage:"bundle_ready"});
                if (d?.type==="render_stats") window.record49({stage:"reply"});
                if (d?.type==="first_present" || d?.type==="error") window.record49({stage:d.type});
                if (d?.type==="process_exit") {
                    const f=d.fault;
                    window.record49({stage:d.type,code:d.exitCode,crashed:!!d.crashed,
                        fault:d.crashed && f ? {eip:f.eip,thread:f.threadId,error:f.errorCode,
                            kind:/PE load failed/i.test(f.reason)?"pe_load":/access violation/i.test(f.reason)?"access":"other"} : null});
                }
            });
            void window.loadApp("/"+name+".wgb");
        },name);
        const launched=now();
        while (!result.outcome && now()-launched<(lifetime ? 180000 : 13000)) {
            await page.evaluate(()=>window.worker.postMessage({type:"render_stats"}));
            await page.waitForTimeout(400);
            const loaded=events.find(e=>e.stage==="pe_loaded");
            if (!lifetime && loaded && now()-loaded.ms>8500 && now()-lastReply<1200) finish("waiting");
        }
        finish(now()-lastReply<1200 ? "waiting" : "no_reply");
    } catch (err) {
        finish("harness_error");
        console.error(name,err.message.slice(0,140));
    } finally { await page.close().catch(()=>{}); }
    return result;
}

module.exports={inspect,chromium};
if (require.main===module) (async()=>{
    fs.mkdirSync("build",{recursive:true});
    const previous=fs.existsSync(destination) ? JSON.parse(fs.readFileSync(destination)) : null;
    const browser=await chromium.launch({channel:"msedge",headless:true});
    const report={edge:browser.version(),runs:[]};
    try {
        for (const [name,expected] of Object.entries(scenarios)) {
            const r=await inspect(browser,name);
            const old=previous?.runs.find(x=>x.name===name);
            const signature=x=>x.events.map(({ms,...event})=>JSON.stringify(event));
            r.changed=old ? old.outcome!==r.outcome || JSON.stringify(signature(r))!==JSON.stringify(signature(old)) : null;
            r.pass=r.outcome===expected && r.events.some(e=>e.stage==="pe_loaded");
            if (name==="exit-49") r.pass &&= r.events.some(e=>e.stage==="dll_missing" && /^absent49(\.dll)?$/.test(e.dll))
                && r.events.some(e=>e.stage==="unimplemented" && e.api==="GetProcessIoCounters");
            if (name==="init48") r.pass &&= r.events.some(e=>e.stage==="dll_mapped" && /^probehelper(\.dll)?$/.test(e.dll));
            report.runs.push(r);
            console.log(name,r.outcome,r.pass,r.replies,r.events.map(e=>e.stage+":"+(e.api||e.dll||"")).join(" "));
            if (!r.pass) process.exitCode=1;
        }
    } finally {
        fs.writeFileSync(destination,JSON.stringify(report,null,2));
        await browser.close();
    }
})().catch(e=>{console.error(e);process.exitCode=1;});
