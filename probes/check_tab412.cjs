// SPDX-License-Identifier: MIT
// A dedicated headless Edge guest without Playwright's always-focused page override.
const {spawn}=require("node:child_process");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const {instruments,origin}=require("./check_services.cjs");
const {decode}=require("./check_integration411.cjs");
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const dir=path.resolve("build/phase412");
fs.mkdirSync(dir,{recursive:true});
const result={checks:[]};
const edge=spawn(process.env.EDGE_EXE||path.join(process.env["ProgramFiles(x86)"],"Microsoft/Edge/Application/msedge.exe"),
    ["--headless=new","--no-first-run","--disable-background-networking","--no-default-browser-check",
     "--remote-debugging-pipe","--user-data-dir="+fs.mkdtempSync(dir+"/tabs-"),"about:blank"],
    {windowsHide:true,stdio:["ignore","ignore","ignore","pipe","pipe"]});
let id=0, buffer="";
const requests=new Map();
edge.stdio[4].setEncoding("utf8");
edge.stdio[4].on("data",chunk=>{
    const packets=(buffer+chunk).split("\0");
    buffer=packets.pop();
    for(const raw of packets) {
        const msg=JSON.parse(raw);
        requests.get(msg.id)?.(msg);
    }
});
function send(method,params={},sessionId){
    return new Promise((resolve,reject)=>{
        const key=++id;
        const timer=setTimeout(()=>{requests.delete(key);reject(Error(method+" timeout"));},10000);
        requests.set(key,msg=>{
            clearTimeout(timer);requests.delete(key);
            if(msg.error) reject(Error(msg.error.message)); else resolve(msg.result);
        });
        edge.stdio[3].write(JSON.stringify({id:key,method,params,sessionId})+"\0");
    });
}
async function run(){
    const {targetId}=await send("Target.createTarget",{url:"about:blank"});
    const {sessionId}=await send("Target.attachToTarget",{targetId,flatten:true});
    const cmd=(method,params)=>send(method,params,sessionId);
    async function read(expression){
        const v=await cmd("Runtime.evaluate",{expression,returnByValue:true});
        if(v.exceptionDetails)throw Error(v.exceptionDetails.text);
        return v.result.value;
    }
    await cmd("Page.enable");
    await cmd("Emulation.setDeviceMetricsOverride",{width:960,height:720,deviceScaleFactor:1,mobile:false});
    await cmd("Page.addScriptToEvaluateOnNewDocument",{source:"("+instruments.toString()+")()"});
    await cmd("Page.navigate",{url:origin+"/?game=dev"});
    for(let i=0;i<100&&!await read("!!window.worker && typeof window.loadApp==='function'");i++)await sleep(150);
    for(const type of ["mousePressed","mouseReleased"])
        await cmd("Input.dispatchMouseEvent",{type,x:480,y:360,button:"left",clickCount:1});
    await read("window.vis=[document.visibilityState]; document.addEventListener('visibilitychange',()=>vis.push(document.visibilityState)); window.worker.addEventListener('message',({data})=>{if(data.type==='process_exit')window.ended=[data.exitCode,data.crashed]}); void window.loadApp('/soak412.wgb')");
    async function sample(active){
        for(let i=0;i<60;i++){
            await sleep(220);
            const box=await read("(()=>{const b=document.querySelector('canvas')?.getBoundingClientRect();return b&&{x:b.x,y:b.y,width:b.width,height:b.height}})()");
            if(!box?.width)continue;
            const png=Buffer.from((await cmd("Page.captureScreenshot",{format:"png"})).data,"base64");
            const s=decode(png,box);
            if(!s||s.rgb!==(active?"ff8020":"2060e0")||s.bars[0]!== (active?"active":"ok")) continue;
            const hz=await read("(()=>{if(!window.meter)return 0;const bins=new Float32Array(meter.frequencyBinCount);meter.getFloatFrequencyData(bins);const peak=Math.max(...bins);return peak>-80?bins.indexOf(peak)*meter.context.sampleRate/meter.fftSize:0})()");
            if(Math.abs(hz-441)>10) continue;
            result.checks.push({...s,hz});
            return s;
        }
        throw Error("No matching frame/audio");
    }
    const key=(type,code,n)=>cmd("Input.dispatchKeyEvent",{type,code,key:code==="Space"?" ":code,windowsVirtualKeyCode:n});
    const first=await sample(false);
    await read("window.pad.connected=true;window.pad.buttons[0]={pressed:true,value:1}");
    await key("keyDown","Space",32);
    const saved=await sample(true);
    assert.equal(saved.bars[2],"ok");
    await key("keyUp","Space",32);
    await read("window.pad.buttons[0]={pressed:false,value:0}");
    await sample(false);
    const tab=await send("Target.createTarget",{url:"about:blank"});
    await send("Target.activateTarget",tab);
    await sleep(3000);
    await send("Target.activateTarget",{targetId});
    await sleep(300);
    result.visibility=await read("window.vis");
    const last=await sample(false);
    assert(last.frame>first.frame && last.bars[2]==="ok");
    await key("keyDown","Space",32);
    await sample(true);
    await key("keyUp","Space",32);
    await key("keyDown","Escape",27);
    for(let i=0;i<40&&!result.exit;i++){await sleep(200);result.exit=await read("window.ended");}
    assert.equal(result.exit?.[0],0);
    assert(!result.exit[1]);
    assert.deepEqual(result.visibility,["visible","hidden","visible"]);
    result.pass=true;
}
run().catch(e=>{result.error=e.message;process.exitCode=1;}).finally(async()=>{
    console.log(result);
    fs.writeFileSync(dir+"/tab.json",JSON.stringify(result,null,2));
    await send("Browser.close").catch(()=>edge.kill());
});
