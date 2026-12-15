async action => {
    const {aotCache} = await import(location.origin+"/src/worker/core/cpu/aot-cache.ts");
    if (action === "status") return aotCache.entered();
    globalThis.__op611 = async w => {
        const t = performance.now();
        const out = {action};
        if (action === "record") {
            aotCache.clear();
            aotCache.armAll(384);
            w.jit_clear_cache_js();
        } else if (action === "prepare") {
            out.capture = aotCache.recordingStats();
            try { out.snapshot = await aotCache.snapshot(); }
            finally { aotCache.disarm(); }
            const units = aotCache.getUnits();
            out.prepared = 0;
            for (let i=0;i<units.length;i+=8) {
                await Promise.all(units.slice(i,i+8).map(async u=>{
                    u.module=await WebAssembly.compile(u.bytes);
                    out.prepared++;
                }));
            }
        } else if (action === "reject") {
            const unit = aotCache.getUnits().find(u=>u.pages.length);
            if (!unit) throw Error("No validation candidate");
            const page = unit.pages[0], original = page.sha;
            w.jit_clear_cache_js();
            try {
                page.sha = "invalid-test-digest";
                const {registered,refused} = await aotCache.replay();
                out.registered=registered;
                out.refused=refused;
                if (!refused["content-mismatch"]) throw Error("Expected rejection");
            } finally { page.sha = original; }
        } else if (action === "jit" || action === "hybrid") {
            w.jit_clear_cache_js();
            if (action === "hybrid") {
                const {registered,refused} = await aotCache.replay();
                out.registered=registered;
                out.refused=refused;
            }
        } else throw Error("Unsupported mode");
        out.ms=performance.now()-t;
        out.initial=aotCache.entered();
        return out;
    };
    try {
        await globalThis.__flags63({enabled:false,force:true});
        return globalThis.__answer611;
    } finally {
        delete globalThis.__op611;
        delete globalThis.__answer611;
    }
}
