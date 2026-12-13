/* SPDX-License-Identifier: MIT. Only called in the isolated snapshot424 fixture. */
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");

async function inspectOverlay(action) {
    const vfs = System.getInstance().fileSystem;
    const file = "C:\\phase425.dat";
    if (action === "delete") {
        if (!await vfs.deleteFile(file)) throw Error("delete failed");
    } else if (action !== null) {
        const h = await vfs.open(file, 0x40000000, 2);
        const bytes = new TextEncoder().encode(action);
        if (!h || await vfs.write(h,bytes) !== bytes.length) throw Error("write failed");
    }
    await vfs.flushAll();
    if (vfs.pendingOverlayWrites()) throw Error("writes pending");
    const rows = await vfs.describeOverlay();
    const entry = vfs.statEntry(file);
    if (!entry) return {rows,bytes:null};
    const h = await vfs.open(file,0x80000000,3);
    if (!h || entry.size>1024) throw Error("unexpected fixture");
    return {rows,bytes:Array.from(await vfs.read(h,entry.size))};
}

module.exports = (rpc,report) => {
    report.overlay=[];
    async function state(action=null) {
        const {rows,bytes}=await rpc("evalWorker","return ("+inspectOverlay.toString()+")("+JSON.stringify(action)+")");
        return {rows,size:bytes?.length??null,sha256:bytes===null?null:createHash("sha256").update(Buffer.from(bytes)).digest("hex")};
    }
    const hash=s=>s===null?null:createHash("sha256").update(s).digest("hex");
    const cases=[
        ["empty",null,null,null],
        ["create","synthetic-save-version-one",null,"synthetic-save-version-one"],
        ["overwrite","save-002",null,"save-002"],
        ["changed",null,"save-003","save-003"],
        ["delete","delete",null,null],
        ["repeat",null,null,null]
    ];
    return async (cycle,sample,advance) => {
        const initial=await sample(1);
        let current=null,firstRestore;
        for (const [name,write,late,expected] of cases) {
            if(name==="delete" && process.argv.includes("--integrity426")){
                await require("./integrity426.cjs")(rpc,cycle,report,initial);
            }
            const before=await state(write);
            if(write!==null)current=write==="delete"?null:write;
            assert.equal(before.sha256,hash(current));
            let durable;
            const step=name==="repeat"?2:1;
            if(step===2)await advance();
            const checkpoint=step===1?initial:await sample(2);
            const resumed=await cycle(step,async()=>{durable=await state(late);});
            if(name==="empty")firstRestore=resumed;
            const after=await state();
            const warning=report.cycles.at(-1).load.overlayChanged;
            report.overlay.push({name,before,durable,after,warning});
            console.log(name,warning,after.size);
            assert.deepEqual(resumed,checkpoint);
            assert.equal(durable.sha256,hash(expected));
            assert.deepEqual(after,durable);
            if(late && process.argv.includes("--integrity426"))assert.deepEqual(before.rows,after.rows);
            assert.equal(warning,late!==null);
            current=expected;
        }
        return [initial,firstRestore,report.samples.at(-1)];
    };
};
