// SPDX-License-Identifier: MIT
// Observe samples on a silent side branch. Never change the system output volume.
const {chromium,origin,instruments}=require("./check_services.cjs");
const {decode}=require("./check_integration411.cjs");
const fs=require("node:fs"),assert=require("node:assert/strict");
const duration=60000;
const report={points:[],pass:false};
async function startMonitor(){
    const meter=window.meter;
    const context=meter.context;
    const processor=`class SilenceMeter extends AudioWorkletProcessor {
        constructor(){
            super();
            this.frames=0;
            this.silent=0;
            this.longest=0;
            this.gaps=0;
            this.port.onmessage=()=>this.port.postMessage({
                frames:this.frames,longest:this.longest,gaps:this.gaps,rate:sampleRate
            });
        }
        process(inputs,outputs){
            const channel=inputs[0]?.[0];
            const length=outputs[0][0].length;
            for(let i=0;i<length;i++){
                this.silent=Math.abs(channel?.[i]||0)<0.00001?this.silent+1:0;
                if(this.silent===Math.ceil(sampleRate/50))this.gaps++;
                this.longest=Math.max(this.longest,this.silent);
            }
            this.frames+=length;
            return true;
        }
    }`;
    const url=URL.createObjectURL(new Blob([processor,
        ";registerProcessor('silence412',SilenceMeter);"],{type:"text/javascript"}));
    await context.audioWorklet.addModule(url);
    URL.revokeObjectURL(url);
    const monitor=new AudioWorkletNode(context,"silence412");
    meter.connect(monitor);
    monitor.connect(context.destination);
    window.sample412=()=>new Promise((resolve,reject)=>{
        const timeout=setTimeout(()=>reject(Error("AudioWorklet timeout")),2500);
        monitor.port.onmessage=({data})=>{
            clearTimeout(timeout);
            resolve({...data,host:performance.now(),audio:context.currentTime,state:context.state});
        };
        monitor.port.postMessage(1);
    });
}
(async()=>{
    fs.mkdirSync("build/phase412",{recursive:true});
    const browser=await chromium.launch({channel:"msedge",headless:true});
    try {
        const p=await browser.newPage({viewport:{width:960,height:720}});
        await p.route("**/*",r=>r.request().url().startsWith(origin+"/")?r.continue():r.abort());
        await p.addInitScript(instruments);
        await p.addInitScript({path: require.resolve("./free_cursor.js")});
        await p.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
        await p.waitForFunction(()=>window.worker&&typeof window.loadApp==="function");
        await p.mouse.click(480,360);
        await p.evaluate(()=>{void window.loadApp("/soak412.wgb");});
        await p.waitForFunction(()=>window.meter?.context.state==="running");
        await p.waitForTimeout(1500);
        await p.evaluate(()=>{window.pad.connected=true});
        await p.waitForTimeout(400);
        await p.keyboard.down("Space");
        await p.evaluate(()=>{window.pad.buttons[0]={pressed:true,value:1};});
        await p.waitForTimeout(500);
        await p.evaluate(startMonitor);
        const canvas=p.locator("canvas").first();
        for(let i=0;i<=60;i++){
            if(i)await p.waitForTimeout(Math.max(0,duration*i/60+report.points[0].at-performance.now()));
            const box=await canvas.boundingBox();
            const frame=decode(await p.screenshot(),box);
            assert(frame?.bars[2]==="ok"&&frame.rgb==="ff8020");
            const at=performance.now();
            const row=await p.evaluate(()=>window.sample412());
            report.points.push({...row,at,frame:frame.frame});
            assert(row.state==="running");
            if(i)assert(frame.frame>report.points[i-1].frame);
        }
        const a=report.points[0],b=report.points.at(-1);
        report.hostMs=b.host-a.host;
        report.clockDeltaMs=(b.audio-a.audio)*1000-report.hostMs;
        report.maxSilenceMs=b.longest*1000/b.rate;
        report.gaps20ms=b.gaps;
        report.pass=b.gaps===0 && b.frames>a.frames;
        console.log(report.hostMs,report.clockDeltaMs,report.maxSilenceMs,b.gaps);
        if(!report.pass)process.exitCode=1;
        await p.keyboard.down("Escape");
        await p.waitForTimeout(600);
    } finally {
        fs.writeFileSync("build/phase412/audio.json",JSON.stringify(report,null,2));
        await browser.close();
    }
})().catch(e=>{console.error(e);process.exitCode=1});
