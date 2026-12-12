// SPDX-License-Identifier: MIT
const {execFileSync}=require("node:child_process");
const assert=require("node:assert/strict");
const sum=(items,key)=>items.reduce((n,x)=>n+x[key],0);
async function renderer(cdp) {
    const processes=(await cdp.send("SystemInfo.getProcessInfo")).processInfo;
    const renderers=processes.filter(x=>x.type==="renderer");
    // Windows private bytes include native allocations, workers and committed WASM.
    const ids=renderers.map(p=>p.id);
    assert.ok(ids.length && ids.every(Number.isSafeInteger));
    const script="(Get-Process -Id "+ids.join(",")+" -ErrorAction Stop | Measure-Object -Property PrivateMemorySize64 -Sum).Sum";
    const privateBytes=Number(execFileSync("powershell.exe",["-NoProfile","-NonInteractive","-Command",script],
        {windowsHide:true,encoding:"utf8"}).trim());
    assert.ok(privateBytes>0);
    return {privateBytes,ids,
        rendererCPU:sum(renderers,"cpuTime"),browserTreeCPU:sum(processes,"cpuTime")};
}
module.exports={renderer};
