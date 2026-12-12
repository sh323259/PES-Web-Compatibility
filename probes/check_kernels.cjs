// SPDX-License-Identifier: MIT
// Run unchanged before and after applying the runtime patch. No game files.
const {createRequire}=require("node:module");
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const {chromium}=createRequire(path.resolve(process.argv[2]||".","package.json"))("playwright-core");
const label=process.argv[3]||"current";
assert.match(label,/^[a-z0-9-]+$/);
const origin="http://127.0.0.1:5174";
const median=xs=>[...xs].sort((a,b)=>a-b)[Math.floor(xs.length/2)];

async function prepare() {
    const {BlobSource,ZipArchive}=await import("/packages/formats/src/zip/index.ts");
    const {buildRomIndex}=await import("/src/worker/runtime/filesystem/wgb-loader.ts");
    const {VirtualFileSystem}=await import("/src/worker/runtime/filesystem/vfs.ts");
    const {transfer}=await import("/src/worker/modules/d3dx9/surface-filter.ts");
    const file=document.querySelector("input").files[0];
    const guard=(v,msg)=>{if(!v) throw Error(msg)};
    const hash=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),
        b=>b.toString(16).padStart(2,"0")).join("");
    const cases=[
        ["box",2048,2048,1024,1024,5],["point",512,512,1536,1536,2],
        ["linear",512,512,1024,1024,3],["none",768,768,1024,1024,1],
        ["triangle",512,512,256,256,4]
    ];
    let data,output;
    window.initBench=name=>{
        window.held=null;
        data=output=null;
        if(name==="index") return;
        const [,w,h,dw,dh,mode]=cases.find(c=>c[0]===name);
        const pitch=4*w+12;
        data=new Uint8Array(pitch*h);
        for(let i=0;i<data.length;i++) data[i]=Math.imul(i+11,2654435761)>>>24;
        output=new Uint8Array(dw*dh*4);
        window.draw=()=>{
            const hr=transfer(data,pitch,{x:0,y:0,w,h},21,dw,dh,21,mode,0,(y,row)=>{
                output.set(row,y*dw*4); return true;
            });
            guard(hr===0,"transfer failed");
        };
    };
    window.bench=async(name,n)=>{
        const start=performance.now();
        if(name==="index") {
            const zip=new ZipArchive(new BlobSource(file));
            await zip.init();
            const parsed=performance.now();
            const index=buildRomIndex(zip,"rom");
            const indexed=performance.now();
            const vfs=new VirtualFileSystem();
            vfs.mountRom(zip,"rom",index);
            const end=performance.now();
            window.held={zip,vfs};
            guard(index.size===99618 && vfs.hasRomFile("C:/BANK40.BIN"),"invalid index");
            return {parse:parsed-start,build:indexed-parsed,mount:end-indexed,total:end-start};
        }
        for(let i=0;i<n;i++) window.draw();
        return {total:(performance.now()-start)/n};
    };
    window.digest=async(name)=>{
        if(name!=="index") return hash(output);
        const {vfs,zip}=window.held;
        const entries=zip.listEntries();
        const text=entries.map(e=>[e.name,e.modified,e.localHeaderOffset,e.uncompressedSize,e.crc32].join("|")).join("\n");
        const directories=["","tiles","자료",...Array.from({length:100},(_,i)=>"tiles/"+String(i).padStart(3,"0"))];
        const listing=directories.map(k=>vfs.listDirectory("C:/"+k).map(e=>[e.name,e.path,e.size,e.kind]));
        guard(listing[3].length===1000 && listing.at(-1).length===574,"directory enumeration");
        return hash(new TextEncoder().encode(text+"\n"+JSON.stringify(listing)));
    };
    return ["index",...cases.map(c=>c[0])];
}

// Exercise uncommon dimensions and unaligned pitches against the general path.
// A nonzero absent color key forces the general path without changing a pixel.
async function verifyPaths(legacy) {
    const {transfer}=await import("/src/worker/modules/d3dx9/surface-filter.ts");
    const {VirtualFileSystem}=await import("/src/worker/runtime/filesystem/vfs.ts");
    const {buildRomIndex}=await import("/src/worker/runtime/filesystem/wgb-loader.ts");
    const files=["rom/one.bin","rom/Mixed/low.dat","rom/Mixed/NAME.dat","rom/Mixed/Sub/a.dat",
        "rom/Mixed/한글.dat","rom/Mixed/end.dat","rom/Root.DAT","./rom/Other/X.ini","rom\\Other\\Y.ini"];
    const archive={listEntries:()=>files.map(name=>({name,uncompressedSize:4,compression:0,isDirectory:false}))};
    const index=buildRomIndex(archive,"rom");
    const vfs=new VirtualFileSystem();
    vfs.mountRom(archive,"rom",index);
    const names=dir=>vfs.listDirectory("C:/"+dir).map(e=>e.name).join(",");
    if(names("mixed")!=="low.dat,NAME.dat,Sub,한글.dat,end.dat" || !vfs.hasRomFile("C:/mixed/name.DAT") ||
        names("other")!=="X.ini,Y.ini" && !(legacy && names("other")==="x.ini,Y.ini")) throw Error("Original spelling or order lost: "+names("mixed")+" / "+names("other"));
    const dims=[[1,1,7,9],[3,5,1,1],[1,9,1,4],[6,1,3,1],[16,8,8,4],[7,11,4,8],
        [17,15,9,7],[7,4,7,8],[16,16,13,16],[4,7,9,13],[65,31,127,12],[11,3,24,9]];
    let cases=0;
    for(const [sw,sh,dw,dh] of dims) {
        const pitch=sw*4+3, bytes=new Uint8Array(sh*pitch+1).subarray(1);
        for(let i=0;i<bytes.length;i++) bytes[i]=(Math.imul(i+73,0x9e3779b1)>>>24)|1;
        for(const from of [21,22]) for(const to of [21,22])
        for(const flags of [1,2,3,0x10003,0x20003,0x70003,5]) {
            if(flags===5 && (dw!==Math.max(sw>>1,1)||dh!==Math.max(sh>>1,1))) continue;
            function copy(key) {
                const dst=new Uint8Array(dw*dh*4);
                const hr=transfer(bytes,pitch,{x:2,y:1,w:sw,h:sh},from,dw,dh,to,flags,key,(y,row)=>{
                    dst.set(row,y*dw*4);return true;
                });
                if(hr) throw Error("transfer failed "+hr);
                return dst;
            }
            const fast=copy(0), general=copy(0x02020202);
            const at=fast.findIndex((v,i)=>v!==general[i]);
            if(at>=0) throw Error(JSON.stringify({sw,sh,dw,dh,from,to,flags,at,fast:fast[at],general:general[at]}));
            cases++;
        }
    }
    const status=transfer(new Uint8Array(64),16,{x:0,y:0,w:4,h:4},21,2,2,21,5,0,()=>false);
    if(status!==0x8876086c) throw Error("failed row write did not propagate");
    return cases;
}

async function run(){
    const browser=await chromium.launch({channel:"msedge",headless:true});
    try {
        const page=await browser.newPage();
        const cdp=await page.context().newCDPSession(page);
        await cdp.send("Performance.enable",{timeDomain:"threadTicks"});
        const cpu=async()=> (await cdp.send("Performance.getMetrics")).metrics.find(m=>m.name==="TaskDuration").value;
        const collect=async()=>{
            await cdp.send("HeapProfiler.collectGarbage");
            const heap=await cdp.send("Runtime.getHeapUsage");
            return heap.usedSize+heap.backingStorageSize;
        };
        await page.route("**/*",r=>{
            const url=r.request().url();
            if(url===origin+"/bench44") return r.fulfill({headers:{"Cross-Origin-Opener-Policy":"same-origin",
                "Cross-Origin-Embedder-Policy":"require-corp"},contentType:"text/html",body:'<input type="file">'});
            return url.startsWith(origin+"/")?r.continue():r.abort();
        });
        await page.goto(origin+"/bench44");
        await page.locator("input").setInputFiles(path.resolve("build/io43/large.wgb"));
        const names=await page.evaluate(prepare);
        const report={edge:browser.version(),label,tests:{}};
        for(const name of names) {
            await page.evaluate(k=>window.initBench(k),name);
            const n=name==="index"?1:3;
            for(let i=0;i<3;i++) await page.evaluate(k=>window.bench(k,1),name);
            const samples=[];
            for(let i=0;i<9;i++) {
                await page.evaluate(()=>{window.held=null;});
                const before=await collect();
                const t=await cpu();
                const row=await page.evaluate(([k,n])=>window.bench(k,n),[name,n]);
                row.threadMs=(await cpu()-t)*1000/n;
                const heap=await cdp.send("Runtime.getHeapUsage");
                row.uncollected=heap.usedSize+heap.backingStorageSize-before;
                row.retained=(await collect())-before;
                samples.push(row);
            }
            const digest=await page.evaluate(k=>window.digest(k),name);
            const medians=Object.fromEntries(Object.keys(samples[0]).map(k=>[k,median(samples.map(s=>s[k]))]));
            report.tests[name]={medians,digest,samples};
            console.log(name,medians);
        }
        report.differentialCases=await page.evaluate(verifyPaths,label==="baseline");
        console.log("Differential cases:",report.differentialCases);
        fs.writeFileSync("build/kernels-"+label+".json",JSON.stringify(report,null,2));
        if(process.argv[4]) {
            const old=JSON.parse(fs.readFileSync("build/kernels-"+process.argv[4]+".json","utf8"));
            for(const k of names) assert.equal(report.tests[k].digest,old.tests[k].digest,k);
            console.log("All hashes matched");
        }
    } finally {await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1});
