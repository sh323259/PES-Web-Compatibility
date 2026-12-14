// SPDX-License-Identifier: MIT
// Differential testing of the x86 coast probe on a local BottleShip v0.8.0 server.
const {createRequire} = require("node:module");
const fs = require("node:fs"), path = require("node:path");
const assert = require("node:assert/strict");
const deps = createRequire(path.resolve(process.argv[2] || ".", "package.json"));
const {chromium} = deps("playwright-core"), {PNG} = deps("pngjs");
const origin = "http://127.0.0.1:5174";
const modes = {c:"camera",z:"depth",l:"light",g:"grain",t:"pattern",a:"opaque",s:"shadow"};

function diff(a,b,threshold=0) {
    assert.equal(a.length,b.length);
    let n=0;
    for(let i=0;i<a.length;i+=4) {
        if(Math.max(Math.abs(a[i]-b[i]),Math.abs(a[i+1]-b[i+1]),Math.abs(a[i+2]-b[i+2]))>threshold) n++;
    }
    return n;
}
async function stats(page) {
    return page.evaluate(()=>new Promise((resolve,reject)=>{
        const w=window.worker;
        function receive({data}) {
            if(data.type!=="render_stats") return;
            clearTimeout(timer);
            w.removeEventListener("message",receive);
            if(!data.ok) return reject(Error(data.error));
            const {frames,presents,drawCalls}=data.stats;
            resolve({ms:performance.now(),frames,presents,drawCalls});
        }
        const timer=setTimeout(()=>{w.removeEventListener("message",receive);reject(Error("No render stats"));},4000);
        w.addEventListener("message",receive);
        w.postMessage({type:"render_stats"});
    }));
}
async function run() {
    fs.mkdirSync("build",{recursive:true});
    const browser=await chromium.launch({channel:"msedge",headless:true});
    const report={edge:browser.version(),changes:{},rates:{}};
    try {
        const page=await browser.newPage({viewport:{width:960,height:720}});
        page.on("console",m=>{if(/Create(Vertex|Pixel)Shader |WGSL error|GPUValidationError|OutputDebugStringA/.test(m.text()))
            console.log(m.text().slice(0,250));});
        await page.route("**/*",r=>r.request().url().startsWith(origin+"/") ? r.continue() : r.abort());
        await page.addInitScript({path: require.resolve("./free_cursor.js")});
        await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
        report.adapter=await page.evaluate(async()=>{
            const a=await navigator.gpu?.requestAdapter();
            if(!a||!crossOriginIsolated) throw Error("WebGPU or cross-origin isolation unavailable");
            return {vendor:a.info.vendor,architecture:a.info.architecture};
        });
        await page.waitForFunction(()=>typeof window.loadApp==="function" && !!window.worker);
        await page.evaluate(()=>window.loadApp("/coast.exe"));
        const canvas=page.locator("canvas").first();
        async function capture(label,accept) {
            const deadline=Date.now()+16000;
            let png;
            do {
                await page.waitForTimeout(220);
                const box=await canvas.boundingBox();
                if(!box||box.width<500) continue;
                png=await page.screenshot({clip:box});
                const frame=PNG.sync.read(png);
                if(!accept(frame)) continue;
                fs.writeFileSync("build/coast-"+label+".png",png);
                return frame;
            } while(Date.now()<deadline);
            if(png) fs.writeFileSync("build/coast-failed.png",png);
            throw Error("Missing expected frame: "+label);
        }
        const {data:base,width,height}=await capture("base",({data,width,height})=>{
            const rgb=(u,v)=>data.readUInt32BE(4*(Math.floor(u*width)+width*Math.floor(v*height)))>>>8;
            return rgb(.05,.2)===0xc5e7ef && rgb(.5,.5)!==0xc5e7ef && rgb(.5,.75)!==0xc5e7ef;
        });
        report.clip=[width,height];
        const frames={};
        for(const [key,label] of Object.entries(modes)) {
            await page.keyboard.down(key);
            const frame=await capture(label,f=>f.width===width && f.height===height && diff(base,f.data)>300);
            const changed=diff(base,frame.data,2);
            frames[key]=frame.data;
            report.changes[label]=changed;
            console.log(label,changed);
            await page.keyboard.up(key);
            await capture("restored",f=>f.width===width && f.height===height && diff(base,f.data)===0);
        }
        // The same shadow is absent in S and fully opaque in A. Check the
        // independently predicted source-over blend for interior pixels.
        let tested=0,matched=0;
        for(let i=0;i<base.length;i+=4) {
            if(Math.abs(frames.s[i+1]-frames.a[i+1])<60) continue;
            tested++;
            let ok=true;
            for(let j=i;j<i+3;j++)
                if(Math.abs(.48*frames.a[j]+.52*frames.s[j]-base[j])>3) ok=false;
            if(ok) matched++;
        }
        report.blend={matched,tested};
        console.log("blend",report.blend);
        // The worker exposes the guest Present boundary independently of render
        // frames. Measure that counter only, without screenshots inside the window.
        for(const mode of ["fixed","orbit"]) {
            if(mode==="orbit") {
                await page.keyboard.down("m");
                const moving=await capture("orbit",f=>diff(base,f.data,2)>5000);
                await capture("orbit-next",f=>diff(moving.data,f.data,2)>5000);
            }
            await page.waitForTimeout(1000);
            const samples=[await stats(page)];
            for(let i=0;i<5;i++) {
                await page.waitForTimeout(1000);
                const sample=await stats(page);
                assert.ok(sample.presents>samples.at(-1).presents,"Present counter stalled");
                samples.push(sample);
            }
            const start=samples[0],end=samples.at(-1);
            const perSecond=(end.presents-start.presents)*1000/(end.ms-start.ms);
            report.rates[mode]={samples,perSecond};
            console.log(mode,perSecond,"guest presents/s",report.adapter);
        }
        await page.keyboard.up("m");
        await capture("restored",f=>diff(base,f.data)===0);
        const at=(buf,u,v)=>buf.readUInt32BE(4*(Math.floor(u*width)+width*Math.floor(v*height)))>>>8;
        // The camera sees the lighthouse base over the sea. With depth disabled
        // the last drawn turquoise sea disc covers the lower cliff.
        const cliff=at(base,.5,.69),sea=at(frames.z,.5,.69);
        report.depthProbe={cliff,sea};
        assert.ok((cliff>>16)>(cliff&255) && (sea>>16)<(sea&255));
        fs.writeFileSync("build/coast.json",JSON.stringify(report,null,2));
        assert.ok(tested>500 && matched/tested>.95);
        for(const change of Object.values(report.changes)) assert.ok(change>300);
    } finally {await browser.close();}
}
module.exports={stats};
if (require.main===module) run().catch(e=>{console.error(e);process.exitCode=1});
