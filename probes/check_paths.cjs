// SPDX-License-Identifier: MIT
// Browser-only comparison. No guest execution and no file uploads.
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const deps=require("node:module").createRequire(path.resolve(process.argv[2]||".","package.json"));
const {chromium}=deps("playwright-core");
const origin="http://127.0.0.1:5174";
const root=path.resolve("build/io43");

async function compare(browser,name) {
    const page=await browser.newPage();
    try {
        await page.route("**/*",route=>{
            const url=route.request().url();
            if(url===origin+"/read-test") return route.fulfill({contentType:"text/html",
                body:'<input id="archive" type="file"><input id="folder" type="file" webkitdirectory multiple>'});
            return url.startsWith(origin+"/") && route.request().method()==="GET" ? route.continue() : route.abort();
        });
        await page.goto(origin+"/read-test");
        await page.locator("#archive").setInputFiles(path.join(root,name+".wgb"));
        const start=performance.now();
        await page.locator("#folder").setInputFiles(path.join(root,name));
        const selectMs=performance.now()-start;
        const result=await page.evaluate(async()=>{
            const {ZipArchive,BlobSource}=await import("/packages/formats/src/zip/index.ts");
            function check(ok,label) { if(!ok) throw Error(label); }
            const file=document.querySelector("#archive").files[0];
            class Meter extends BlobSource {
                bytes=0; reads=0;
                async readRange(a,b) {
                    const data=await super.readRange(a,b);
                    this.bytes+=data.length; this.reads++;
                    return data;
                }
            }
            const meter=new Meter(file), zip=new ZipArchive(meter);
            const start=performance.now();
            await zip.init();
            const indexMs=performance.now()-start, indexBytes=meter.bytes,indexReads=meter.reads;
            const entries=zip.listEntries().length;
            const bank=zip.getEntry("rom/bank40.bin");
            const size=bank.uncompressedSize;
            const looseStart=performance.now();
            const loose=new Map(Array.from(document.querySelector("#folder").files,f=>[f.name,f]));
            const mapMs=performance.now()-looseStart;
            check(loose.size===257 && loose.get("bank40.bin").size===size,"folder size");
            const readLoose=async (key,offset,amount)=>{
                const blob=loose.get(key).slice(offset,offset+amount);
                return new Uint8Array(await blob.arrayBuffer());
            };
            const readZip=(key,offset,amount)=>zip.readEntryRange(
                key==="bank40.bin"?bank:zip.getEntry("rom/tiles/000/"+key),offset,amount);
            const word=a=>new DataView(a.buffer,a.byteOffset,a.byteLength).getUint32(0,true);
            async function run(read) {
                let bytes=0;
                const t=performance.now();
                for(let i=0;i<256;i++) {
                    const k=(i*73+17)%256;
                    const data=await read(String(k).padStart(5,"0")+".dat",0,4);
                    check(word(data)===0x60000000+k,"shuffled small files");
                    bytes+=data.length;
                }
                const tinyMs=performance.now()-t;
                const b=performance.now();
                for(const [pos,magic] of [[size-4,0x51520028],[524286,0x78563412],[0,0x41420000]]) {
                    const data=await read("bank40.bin",pos,4);
                    check(word(data)===magic,"boundary "+pos); bytes+=data.length;
                }
                check((await read("bank40.bin",size,32)).length===0,"EOF");
                const end=await read("bank40.bin",size-2,64);
                check(end.length===2&&end[0]===0x52&&end[1]===0x51,"short read");
                bytes+=end.length;
                for(let i=0;i<32;i++) {
                    const offset=8192+((i*37+5)%32)*8192;
                    const data=await read("bank40.bin",offset,4096);
                    check(data.length===4096&&data.every(x=>x===0),"sparse window");
                    bytes+=data.length;
                }
                const crossing=await read("bank40.bin",524288-4096,8192);
                check(crossing.length===8192&&word(crossing.subarray(4094))===0x78563412,"8 KiB crossing");
                bytes+=crossing.length;
                return {tinyMs,windowsMs:performance.now()-b,bytes};
            }
            const folder=await run(readLoose);
            const archive=await run(readZip);
            const rawBytes=meter.bytes-indexBytes;
            // Probe every bank in a non-sequential order. Its last four bytes
            // include the bank ID, so a truncated or aliased offset cannot pass.
            for(let i=0;i<41;i++) {
                const k=(i*17+3)%41;
                const entry=zip.getEntry("rom/bank"+String(k).padStart(2,"0")+".bin");
                check(entry.uncompressedSize===size,"bank length");
                check(word(await zip.readEntryRange(entry,size-4,4))===0x51520000+k,"bank ID "+k);
            }
            const extra=async (key)=>zip.readEntry(zip.getEntry("rom/"+key));
            check(new TextDecoder().decode(await extra("자료/한글.txt"))==="테스트","UTF-8 path");
            const state=await extra("state.dat");
            check(state.length===12&&word(state)===0x11223344&&new TextDecoder().decode(state.slice(4))==="old-tail","ROM changed");
            const t=performance.now();
            for(let i=0;i<99574;i++) {
                const key="rom/tiles/"+String(Math.floor(i/1000)).padStart(3,"0")+"/"+String(i).padStart(5,"0")+".dat";
                check(zip.getEntry(key)?.uncompressedSize===4,"index lookup "+i);
            }
            return {entries,indexMs,indexBytes,indexReads,bankOffset:bank.localHeaderOffset,
                allTileLookupsMs:performance.now()-t,folder:{...folder,files:loose.size,mapMs},
                archive:{...archive,rawBytes},verifiedBankTails:41,romUnchanged:true,utf8:true};
        });
        assert.equal(result.entries,99620);
        if(name==="large") assert.ok(result.bankOffset>2**32);
        assert.equal(result.folder.bytes,result.archive.bytes);
        result.folder.selectMs=selectMs;
        return result;
    } finally {await page.close();}
}
(async()=>{
    const browser=await chromium.launch({channel:"msedge",headless:true});
    try {
        for(const name of ["small","large"]) {
            const result=await compare(browser,name);
            console.log(name,result);
            fs.writeFileSync("build/paths-"+name+".json",JSON.stringify(result,null,2));
        }
    } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
