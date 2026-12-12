const fs = require("node:fs");
const {inspect,chromium} = require("./check_diag49.cjs");
const native = JSON.parse(fs.readFileSync("build/tls410/native.json"));
(async()=>{
    const browser = await chromium.launch({channel:"msedge",headless:true});
    const runs = [];
    try {
        for (const name of ["control","callbacks"]) {
            if (native[name]?.length!==2) throw Error("Missing Windows reference runs");
            for (const expected of native[name]) {
                const r = await inspect(browser,name+"-410");
                const exit = r.events.find(e=>e.stage==="process_exit");
                const tables = r.events.filter(e=>e.stage==="tls_table").length;
                const pass = r.outcome==="nonzero_exit" && exit?.code===expected &&
                    tables===(name==="control" ? 0 : 2);
                console.log(name,r.outcome,exit?.code,tables,pass);
                runs.push({...r,expected,pass});
                if (!pass) process.exitCode=1;
            }
        }
    } finally {
        fs.writeFileSync("build/tls410/browser.json",JSON.stringify({edge:browser.version(),runs},null,2));
        await browser.close();
    }
})().catch(e=>{console.error(e);process.exitCode=1;});
