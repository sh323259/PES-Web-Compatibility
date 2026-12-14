// Usage: node probes/check_shader.cjs <folder with playwright-core and pngjs>
const { createRequire } = require("node:module");
const path = require("node:path");
const fs = require("node:fs");
const deps = createRequire(path.resolve(process.argv[2] || ".", "package.json"));
const { chromium } = deps("playwright-core");
const { PNG } = deps("pngjs");
const origin = "http://127.0.0.1:5174";
const runtime = process.argv.includes("--hlsl");

async function checkFrame(page, phase, expected) {
    const deadline = Date.now() + 12000;
    let center, outside;
    do {
        await page.waitForTimeout(350);
        const frame = await page.screenshot();
        const { data, width, height } = PNG.sync.read(frame);
        const pixel = (x, y) => {
            const index = 4 * (width * y + x);
            return data.subarray(index, index + 3).toString("hex");
        };
        center = pixel(width / 2, height / 2);
        outside = pixel(width / 4, height / 2);
        if (center === expected && outside === "101820") {
            fs.writeFileSync(path.join("build", (runtime ? "hlsl-" : "") + phase + ".png"), frame);
            console.log(phase, center, outside);
            return;
        }
    } while (Date.now() < deadline);
    throw new Error(phase + " expected " + expected + "/101820, got " + center + "/" + outside);
}

async function run() {
    fs.mkdirSync("build", { recursive: true });
    const browser = await chromium.launch({ channel: "msedge", headless: true });
    try {
        const page = await browser.newPage({ viewport: { width: 960, height: 720 } });
        await page.route("**/*", route => route.request().url().startsWith(origin + "/")
            ? route.continue() : route.abort());
        await page.addInitScript({path: require.resolve("./free_cursor.js")});
        await page.goto(origin + "/?game=dev", { waitUntil: "domcontentloaded" });
        const ready = await page.evaluate(async () =>
            crossOriginIsolated && !!(await navigator.gpu?.requestAdapter()));
        if (!ready) throw new Error("Check WebGPU and COOP/COEP headers");
        console.log("Edge", browser.version());
        await page.waitForFunction(() => typeof window.loadApp === "function" && !!window.worker);
        await page.evaluate(url => window.loadApp(url), runtime ? "/hlsl.exe" : "/shader_input.exe");
        await checkFrame(page, "idle", "2060e0");
        await page.keyboard.down("Space");
        await checkFrame(page, "press", "ff8020");
        await page.keyboard.up("Space");
        await checkFrame(page, "release", "2060e0");
    } finally {
        await browser.close();
    }
}

run().catch(error => {
    console.error(error.message);
    process.exitCode = 1;
});
