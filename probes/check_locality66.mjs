// Standalone 32-bit multiboot fixtures. No game files.
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";
const root = new URL("../../bottleship-v080/vendor/v86/build/", import.meta.url);
const { V86 } = await import(new URL("libv86.mjs", root));
const wasm_path = fileURLToPath(new URL("v86.wasm", root));
const bench = process.argv[3] === "--bench";
const iterations = bench ? 5000000 : 500000;

function image(slot, esp) {
    const buffer = new ArrayBuffer(4096);
    const dv = new DataView(buffer);
    const base = 0x100000, magic = 0x1badb002;
    [magic,65536,-magic-65536,base,base,base+4096,base+4096,base+64]
        .forEach((word, i) => dv.setUint32(i*4,word,true));
    let pos = 64;
    const emit = (...bytes) => bytes.forEach(b => dv.setUint8(pos++,b));
    const word = n => { dv.setUint32(pos,n,true); pos+=4; };
    emit(0xbc); word(esp);
    emit(0xb9); word(iterations);
    emit(0x31,0xd2,0xdb,0xe3); // zero checksum and reset FPU
    const loop = pos;
    if (slot === 10) {
        emit(0xd9,0xe8,0xd9,0xe8); // two 1.0s
        for (let i=0;i<8;i++) emit(0xd8,0xc1); // add ST(1)
        emit(0xdb,0x1d); word(base+0x3000); // fistp
        emit(0xdd,0xd8,0x03,0x15); word(base+0x3000); // pop and add integer
    } else {
        emit(0x51,0x6a,3,0x6a,5,0x6a,7);
        // Positional weights expose reordered writes even if the sum is unchanged.
        for (let i=0;i<4;i++) emit(0x58,0xc1,0xe0,i,0x01,0xc2);
    }
    emit(0x49,0x0f,0x85); word(loop-pos-4);
    emit(0xf4,0xeb,0xfe);
    return buffer;
}

async function run(slot, esp, mode) {
    const emu = new V86({autostart:false, memory_size:16<<20, wasm_path,
                         disable_jit:mode<0?1:0, log_level:0});
    try {
        return await new Promise((resolve,reject) => {
            let start;
            const timer = setTimeout(()=>reject(Error("no halt")),20000);
            emu.bus.register("cpu-event-halt", () => {
                clearTimeout(timer);
                const cpu=emu.v86.cpu, w=cpu.wm.exports;
                const hit=Number(w.profiler_dispatch_stat_get(slot===10?13:16));
                resolve({ms:Math.round((performance.now()-start)*1000)/1000, blocks:Number(w.profiler_dispatch_stat_get(0)), checksum:cpu.reg32[2]>>>0, stack:cpu.reg32[4]>>>0, hit});
            });
            emu.add_listener("emulator-loaded",()=>{
                const cpu=emu.v86.cpu;
                cpu.reboot_internal();
                cpu.reset_memory();
                cpu.load_multiboot(image(slot,esp));
                const w=cpu.wm.exports;
                w.set_relaxed_fpu(1);
                w.set_dispatch_stats(+!bench);
                assert.equal(w.set_jit_config(slot,+(mode===1)),0);
                start=performance.now();
                emu.run();
            });
        });
    } finally { await emu.destroy(); }
}

const slot=Number(process.argv[2]);
assert.ok([10,11].includes(slot));
for (const offset of bench || slot===10?[0]:[0,4,8,12,1,2,3]) {
    const esp=0x200000+offset;
    for (const mode of bench?[0,1,1,0,1,0,0,1]:[-1,0,1]) {
        const result=await run(slot,esp,mode);
        console.log(JSON.stringify({slot,offset,mode,...result}));
        const expected=slot===10?9*iterations:4*iterations*(iterations+1)+29*iterations;
        assert.equal(result.checksum,expected>>>0);
        assert.equal(result.stack,esp);
        if (!bench && mode>=0) assert.ok(result.blocks>0);
        if (!bench && mode===1 && !offset) assert.ok(result.hit>0);
    }
}
