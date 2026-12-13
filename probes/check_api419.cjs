/* SPDX-License-Identifier: MIT */
const {inspect, chromium} = require("./check_diag49.cjs");
const fs = require("node:fs");
(async () => {
    const browser = await chromium.launch({channel:"msedge", headless:true});
    const report = {edge:browser.version(), runs:[]};
    try {
        for (const kind of ["name","ord","timer","legacy","modern"]) {
            const run = await inspect(browser, kind + "-419");
            const code = run.events.find(e=>e.stage==="process_exit")?.code;
            const warnings = run.events.filter(e=>["dll_missing","unimplemented"].includes(e.stage));
            run.pass = run.outcome==="nonzero_exit" && code===119 &&
                run.events.some(e=>e.stage==="pe_loaded") && !warnings.length;
            report.runs.push(run);
            console.log(kind, code, run.pass, warnings.map(e=>e.api || e.dll));
            if (!run.pass) process.exitCode=1;
        }
    } finally {
        await browser.close();
        fs.mkdirSync("build",{recursive:true});
        fs.writeFileSync("build/api419.json",JSON.stringify(report,null,2));
    }
})().catch(e=>{console.error(e);process.exitCode=1;});
