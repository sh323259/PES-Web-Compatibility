// SPDX-License-Identifier: MIT
// Isolated Edge contexts. The touch runs exercise BottleShip's own D-pad overlay.
const {createRequire} = require("node:module");
const fs = require("node:fs");
const path = require("node:path");
const deps = createRequire(path.resolve(process.argv[2] || ".", "package.json"));
const {chromium} = deps("playwright-core");
const {PNG} = deps("pngjs");
const origin = "http://127.0.0.1:5174";
const normal = ["2080e0", "20d080", "f06040", "e0c040"];
const dark = ["104070", "106840", "783020", "706020"];
const filters = process.argv.includes("--filters");
const probes = filters ? [.359375,.640625] : [.35,.65];
const points = [...probes.flatMap(y=>probes.map(x=>[x,y])),[.08,.5],[.92,.5],[.5,.08],[.5,.92]];

async function frame(page, label, expected) {
    const deadline = Date.now()+16000;
    const wanted = [...expected,...Array(4).fill("101820")].join(" ");
    let result, shot;
    do {
        await page.waitForTimeout(220);
        const box = await page.locator("canvas").first().boundingBox();
        if (!box || box.width < 80) continue;
        shot = await page.screenshot({scale:"css"});
        const {width,data} = PNG.sync.read(shot);
        result = points.map(([u,v]) => {
            const i = 4*(Math.floor(box.x+box.width*u)+width*Math.floor(box.y+box.height*v));
            return data.subarray(i,i+3).toString("hex");
        }).join(" ");
        if (result === wanted) {
            fs.writeFileSync("build/sample-"+label+".png",shot);
            console.log(label,result);
            return;
        }
    } while (Date.now() < deadline);
    if (shot) fs.writeFileSync("build/sample-failure.png",shot);
    throw Error(label+" expected "+wanted+" got "+result);
}

async function check(browser, preset) {
    const touch = !!preset;
    const page = await browser.newPage({
        viewport: touch ? {width:900,height:540} : {width:960,height:720},
        hasTouch:touch, isMobile:touch, deviceScaleFactor:touch ? 2 : 1,
    });
    try {
        await page.route("**/*",route => route.request().url().startsWith(origin+"/")
            ? route.continue() : route.abort());
        if (touch) await page.addInitScript(presetId => {
            localStorage.setItem("bottleship_touch_hint_v1","1");
            localStorage.setItem("bottleship_touch_layout_v1:default",JSON.stringify({presetId}));
        },preset);
        await page.addInitScript({path: require.resolve("./free_cursor.js")});
        await page.goto(origin+"/?game=dev",{waitUntil:"domcontentloaded"});
        if (!await page.evaluate(async () => crossOriginIsolated && !!await navigator.gpu?.requestAdapter()))
            throw Error("Missing WebGPU or cross-origin isolation");
        await page.waitForFunction(() => typeof window.loadApp === "function" && !!window.worker);
        if (filters) {
            // RGB565 anchors expanded by hand. The 8x8 output texels at (2,2),
            // (5,2), (2,5), (5,5) mix their nearest neighbors with 7:1 weights.
            const anchors = [[33,130,255],[0,255,132],[255,65,66],[255,211,0]];
            const hex = channels => Buffer.from(channels).toString("hex");
            const linear = anchors.map((row,i) => hex(row.map((c,j) =>
                Math.round((49*c+7*anchors[i^1][j]+7*anchors[i^2][j]+anchors[i^3][j])/64))));
            await page.evaluate(() => window.loadApp("/sampling.exe"));
            await frame(page,"point",anchors.map(hex));
            await page.keyboard.down("Space");
            await frame(page,"linear",linear);
            await page.keyboard.up("Space");
            await frame(page,"point-restored",anchors.map(hex));
            return;
        }
        await page.evaluate(() => window.loadApp("/sample.exe"));
        if (!touch) {
            await frame(page,"desktop",normal);
            await page.keyboard.down("Space");
            await frame(page,"keyboard",dark);
            await page.keyboard.up("Space");
            await frame(page,"keyup",normal);
            return;
        }
        const cdp = await page.context().newCDPSession(page);
        const send = (type,touchPoints=[]) => cdp.send("Input.dispatchTouchEvent",{type,touchPoints});
        async function contactFor(id, index) {
            const button = page.locator('[data-widget-id="'+id+'"]');
            await button.waitFor({state:"visible",timeout:4000});
            const box = await button.boundingBox();
            return {x:box.x+box.width/2,y:box.y+box.height/2,id:index};
        }
        if (preset === "pad") {
            await frame(page,"pad",normal);
            const a = await contactFor("pad-a",1);
            const b = await contactFor("pad-b",2);
            await send("touchStart",[a]);
            await frame(page,"pad-a",dark);
            await send("touchStart",[a,b]);
            await frame(page,"pad-ab",dark.map(rgb=>"00"+rgb.slice(2)));
            await send("touchEnd");
            await frame(page,"pad-up",normal);
            if (process.argv.includes("--memory")) {
                const memory = await page.evaluate(async () => {
                    if (!performance.measureUserAgentSpecificMemory) return null;
                    const {bytes} = await performance.measureUserAgentSpecificMemory();
                    return bytes;
                });
                console.log("Page memory estimate (bytes)",memory);
            }
            return;
        }
        for (const orientation of ["landscape","portrait"]) {
            if (orientation === "portrait") await page.setViewportSize({width:540,height:900});
            await frame(page,orientation,normal);
            const contact = [await contactFor("a",1)];
            await send("touchStart",contact);
            await frame(page,orientation+"-down",dark);
            await send("touchEnd");
            await frame(page,orientation+"-up",normal);
            await send("touchStart",contact);
            await frame(page,orientation+"-again",dark);
            await send("touchCancel");
            await frame(page,orientation+"-cancel",normal);
        }
    } finally {
        await page.context().close();
    }
}

(async () => {
    fs.mkdirSync("build",{recursive:true});
    const browser = await chromium.launch({channel:"msedge",headless:true});
    try {
        console.log("Edge",browser.version());
        if (filters) return await check(browser,null);
        await check(browser,"pad");
        await check(browser,null);
        await check(browser,"dpad-buttons");
    } finally { await browser.close(); }
})().catch(e => {console.error(e); process.exitCode=1;});
