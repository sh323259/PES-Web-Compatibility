/* SPDX-License-Identifier: MIT */
const fs=require("node:fs");
const {inspect,chromium}=require("./check_diag49.cjs");
const dir="build/lifetime423";
const native=JSON.parse(fs.readFileSync(dir+"/native.json"));
(async()=>{
    const browser=await chromium.launch({channel:"msedge",headless:true});
    const runs=[];
    try {
        for (const key of ["stress","retry","shared","reject","stress-control","retry-control"]) {
            const name=key.split("-")[0];
            if (native[name]?.length!==2 || !native[name].every(x=>x===4230)) throw Error("Windows baseline "+name);
            const r=await inspect(browser,name+"-423",key===name?true:"control");
            const samples=r.events.filter(e=>e.stage==="sample");
            const code=r.events.find(e=>e.stage==="process_exit")?.code;
            const first=samples[0],last=samples.at(-1);
            const stress=["stress","retry"].includes(name);
            const pass=r.outcome==="nonzero_exit" && code===4230 && first?.n===1 &&
                last?.n===(stress?1200:130) && last.refs===0 &&
                last.modules===1 && samples.every(e=>e.tls===0 &&
                    (!stress || (e.modules===1 && e.refs===0)) &&
                    (key===name || e.slab===0) && e.bytes-e.slab===first.bytes-first.slab &&
                    e.allocations-e.arenas===first.allocations-first.arenas);
            console.log(key,code,pass,first?.bytes,last?.bytes,last?.slab,last?.tls);
            runs.push({name:key,code,pass,samples,outcome:r.outcome,elapsed:r.elapsed});
            fs.writeFileSync(dir+"/browser.json",JSON.stringify({edge:browser.version(),runs},null,2));
            if (!pass) process.exitCode=1;
        }
    } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
