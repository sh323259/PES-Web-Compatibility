// SPDX-License-Identifier: MIT
const fs=require("node:fs");
const {inspect,chromium}=require("./check_diag49.cjs");
(async()=>{
    const dir="build/phase51";
    const native=JSON.parse(fs.readFileSync(dir+"/native.json"));
    const browser=await chromium.launch({channel:"msedge",headless:true});
    try {
        const run=await inspect(browser,"resource51");
        const exit=run.events.find(e=>e.stage==="process_exit");
        const pass=native===0x510000 && exit?.code===native && !exit.crashed;
        const report={native,edge:browser.version(),run,pass};
        fs.writeFileSync(dir+"/browser.json",JSON.stringify(report,null,2));
        console.log(native.toString(16),exit?.code.toString(16),run.outcome,pass);
        if(!pass) process.exitCode=1;
    } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
