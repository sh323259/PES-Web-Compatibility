// Run against BottleShip's local dev server with a disposable browser context.
const { createRequire } = require("node:module");
const path = require("node:path");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const deps = createRequire(path.resolve(process.argv[2] || ".", "package.json"));
const { chromium } = deps("playwright-core");
const { PNG } = deps("pngjs");
const origin = "http://127.0.0.1:5174";
const init = process.argv.includes("--init");
const compat = process.argv.includes("--compat");
const httpMode = process.argv.includes("--winhttp");
const filters = process.argv.includes("--filters");
const textures = process.argv.includes("--textures");

function instruments() {
    // Emulate the browser's standard mapping. The guest still calls XInput.
    window.pad = {id:"Synthetic pad", mapping:"standard", index:0, connected:false,
        axes:[0,0,0,0], buttons:Array.from({length:17}, () => ({pressed:false, value:0}))};
    Object.defineProperty(navigator, "getGamepads", {value: () => window.pad.connected ? [window.pad] : []});
    const connect = AudioNode.prototype.connect;
    AudioNode.prototype.connect = function (target, ...args) {
        if (target === this.context.destination) {
            const meter = this.context.createAnalyser();
            meter.fftSize = 8192;
            connect.call(this, meter);
            window.meter = meter;
        }
        return connect.call(this, target, ...args);
    };
}

async function sample(page, phase) {
    const canvas = page.locator("canvas").first();
    const deadline = Date.now() + 12000;
    let state, frame, recognized = false;
    do {
        await page.waitForTimeout(350);
        const error = await page.locator("body").innerText();
        if (error.includes("PE load failed")) {
            await page.screenshot({path:"build/services-"+phase+"-load-error.png"});
            throw Error(error.slice(error.indexOf("PE load failed"),error.indexOf("PE load failed")+250));
        }
        const box = await canvas.boundingBox();
        if (!box || box.width < 100) continue;
        frame = await page.screenshot();
        const {data, width} = PNG.sync.read(frame);
        state = Array.from({length:10}, (_,i) => {
            const x = Math.floor(box.x + (i+0.5)*box.width/10);
            const y = Math.floor(box.y + box.height/2);
            const offset = 4*(y*width+x);
            const rgb = data.subarray(offset,offset+3).toString("hex");
            return ({d63447:"fail","20bc80":"ok",ffa028:"active","526074":"absent","9750cc":"no-lib"})[rgb] || rgb;
        });
        recognized = state.every(v=>["ok","fail","active","absent","no-lib"].includes(v));
        if (recognized) break;
    } while (Date.now() < deadline);
    if (!state) throw Error("No canvas");
    fs.writeFileSync("build/services-"+phase+".png",frame);
    console.log(phase, state.join(" "));
    if (!recognized) throw Error("Unrecognized frame");
    return state;
}

async function run() {
    fs.mkdirSync("build", {recursive:true});
    const browser = await chromium.launch({channel:"msedge", headless:true});
    try {
        const page = await browser.newPage({viewport:{width:960, height:720}});
        await page.route("**/*", r => r.request().url().startsWith(origin+"/") ? r.continue() : r.abort());
        await page.addInitScript(instruments);
        page.on("console", m => {
            if (/probehelper|D3DXCompileShader|D3DXCreateTexture|fatal|exception|winhttp/i.test(m.text()))
                console.log(m.text().slice(0,220));
        });
        async function boot() {
            await page.addInitScript({path: require.resolve("./free_cursor.js")});
            await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
            await page.waitForFunction(()=>typeof window.loadApp === "function" && !!window.worker);
            await page.mouse.click(480,360);
            await page.evaluate(url=>window.loadApp(url), filters ? "/filters.wgb" : textures ? "/textures.wgb" :
                init ? "/init48.wgb" : compat ? "/compat47.wgb" : httpMode ? "/http.wgb" : "/services.wgb");
        }
        await boot();
        if (textures || filters) {
            const checks = await sample(page, filters ? "filters" : "textures");
            assert.deepEqual(checks, Array(10).fill("ok"));
            return;
        }
        if (compat || init) {
            const phase = init ? "init48" : "compat47";
            const checks = await sample(page,phase);
            fs.writeFileSync("build/"+phase+".json", JSON.stringify({edge:browser.version(),checks}));
            assert.deepEqual(checks,Array(10).fill("ok"));
            return;
        }
        if (httpMode) {
            const http = await sample(page,"winhttp");
            console.log("WinHTTP loader reached a frame. Platform call:",http[9]);
            assert.equal(http[8], "ok");
            assert.equal(http[9], "ok");
            return;
        }
        const results = {};
        console.log("Edge", browser.version());
        results.idle = await sample(page,"idle");
        await page.evaluate(()=>{window.pad.connected=true});
        results.connected = await sample(page,"connected");
        await page.keyboard.down("Space");
        results.keyboard = await sample(page,"keyboard");
        await page.keyboard.up("Space");
        await page.evaluate(()=>{window.pad.buttons[0]={pressed:true,value:1}});
        results.pad = await sample(page,"pad");
        await page.evaluate(()=>{window.pad.buttons[0]={pressed:false,value:0}});
        results.released = await sample(page,"released");
        const tone = await page.evaluate(()=>{
            const meter = window.meter;
            if (!meter) return null;
            const bins = new Float32Array(meter.frequencyBinCount);
            meter.getFloatFrequencyData(bins);
            const peak = Math.max(...bins);
            return {peak, hz:bins.indexOf(peak)*meter.context.sampleRate/meter.fftSize,
                state:meter.context.state};
        });
        console.log("audio",tone);
        await page.waitForTimeout(1500);
        await page.goto("about:blank");
        await boot();
        results.reopened = await sample(page,"reopened");
        const fields = ["keyboard","pad","sound","dll","writeRead","priorSave",
            "d3dxTexture","hlsl","d3dTexture","compiler"];
        fs.writeFileSync("build/services.json",JSON.stringify({fields,results,tone}, null, 2));
        // D3DX and the compiler are diagnostic columns, not baseline requirements.
        assert.deepEqual(results.idle.slice(0,6), ["ok","absent","ok","ok","ok","absent"]);
        assert.deepEqual(results.connected.slice(0,2), ["ok","ok"]);
        assert.deepEqual(results.keyboard.slice(0,2), ["active","ok"]);
        assert.deepEqual(results.pad.slice(0,2), ["ok","active"]);
        assert.deepEqual(results.released.slice(0,2), ["ok","ok"]);
        assert.equal(results.reopened[5], "ok");
        assert.equal(results.idle[8], "ok");
        assert.ok(tone && tone.state === "running" && tone.peak > -80 && Math.abs(tone.hz-441)<10);
    } finally {
        await browser.close();
    }
}
module.exports={instruments,chromium,PNG,origin};
if (require.main===module) run().catch(e=>{console.error(e.message);process.exitCode=1});
