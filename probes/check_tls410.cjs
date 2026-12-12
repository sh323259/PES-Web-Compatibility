const fs = require("node:fs");
const {inspect,chromium} = require("./check_diag49.cjs");
const threads = process.argv.includes("--threads");
const dir = threads ? "build/thread4101" : "build/tls410";
const native = JSON.parse(fs.readFileSync(dir+"/native.json"));
(async()=>{
    const browser = await chromium.launch({channel:"msedge",headless:true});
    const runs = [];
    try {
        for (const name of (threads ? ["thread","sync","noimport","empty","emptybare"] : ["control","callbacks"])) {
            if (native[name]?.length!==2) throw Error("Missing Windows reference runs");
            for (const expected of native[name]) {
                const r = await inspect(browser,name+(threads ? "-4101":"-410"));
                const exit = r.events.find(e=>e.stage==="process_exit");
                const tables = r.events.filter(e=>e.stage==="tls_table").length;
                const pass = r.outcome==="nonzero_exit" && exit?.code===expected &&
                    tables===(["control","sync"].includes(name) ? 0 : 2);
                console.log(name,r.outcome,exit?.code,tables,pass);
                runs.push({...r,expected,pass});
                if (!pass) process.exitCode=1;
            }
        }
    } finally {
        fs.writeFileSync(dir+"/browser.json",JSON.stringify({edge:browser.version(),runs},null,2));
        await browser.close();
    }
})().catch(e=>{console.error(e);process.exitCode=1;});
