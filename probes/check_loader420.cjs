/* SPDX-License-Identifier: MIT */
const fs = require("node:fs");
const {inspect,chromium} = require("./check_diag49.cjs");
const dir = "build/loader420";
const native = JSON.parse(fs.readFileSync(dir+"/native.json"));
const reference = {bare:134510101,sub:234520102,absolute:234520102,repeat:134510101,missing:126,reject:134511114,retry:134511114};
(async()=>{
    const browser=await chromium.launch({channel:"msedge",headless:true});
    const runs=[];
    try {
        for (const [name,expected] of Object.entries(reference)) {
            if (native[name]?.length!==2 || !native[name].every(code=>code===expected))
                throw Error("Unexpected Windows reference for "+name);
            for (const trial of [1,2]) {
                const run=await inspect(browser,name+"-420");
                const code=run.events.find(e=>e.stage==="process_exit")?.code;
                const pass=run.outcome==="nonzero_exit" && code===expected &&
                    run.events.some(e=>e.stage==="pe_loaded") &&
                    !run.events.some(e=>e.stage==="unimplemented");
                console.log(name,trial,code,pass);
                runs.push({...run,trial,expected,pass});
                if (!pass) process.exitCode=1;
            }
        }
    } finally {
        fs.writeFileSync(dir+"/browser.json",JSON.stringify({edge:browser.version(),runs},null,2));
        await browser.close();
    }
})().catch(e=>{console.error(e);process.exitCode=1;});
