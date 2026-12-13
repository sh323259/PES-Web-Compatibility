// SPDX-License-Identifier: MIT
const assert=require("node:assert/strict");

async function large(operation) {
    const v=System.getInstance().fileSystem;
    const path="C:\\large426.dat",size=16*1024*1024+1;
    if(operation==="delete"){
        if(!await v.deleteFile(path))throw Error("delete large file");
    }else if(operation!==null){
        const h=await v.open(path,0x40000000,2);
        const bytes=new Uint8Array(size);
        bytes[size-1]=operation;
        if(!h || await v.write(h,bytes)!==size)throw Error("write large file");
    }
    await v.flushAll();
    if(v.pendingOverlayWrites())throw Error("pending write");
    if(operation==="delete")return;
    const h=await v.open(path,0x80000000,3);
    const data=await v.read(h,size);
    return {size:data.length,last:data.at(-1),reads:self.read426,rows:await v.describeOverlay()};
}

module.exports=async (rpc,cycle,report,initial)=>{
    const run=op=>rpc("evalWorker","return ("+large.toString()+")("+JSON.stringify(op)+")");
    const before=await run(1);
    assert.deepEqual(await cycle(1,()=>run(2)),initial);
    const after=await run(null);
    report.large={before,after,cycle:report.cycles.length-1};
    console.log("large",after);
    assert.equal(before.last,1);
    assert.equal(after.last,2);
    assert.equal(after.size,16777217);
    assert.deepEqual(before.rows,after.rows);
    assert.equal(report.cycles.at(-1).load.overlayChanged,true);
    assert.equal(after.reads.max,1048576);
    assert.equal(after.reads.count,17);
    await run("delete");
};
