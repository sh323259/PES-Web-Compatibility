// Observe v86's async module submission without changing the returned promise.
(() => {
    const original = WebAssembly.instantiate;
    const totals = { submitted: 0, bytes: 0, submitMs: 0, resolved: 0, latencyMs: 0, failed: 0 };
    globalThis.__jit6102 = () => ({...totals});
    WebAssembly.instantiate = function (code, imports, ...rest) {
        if (!imports?.e || !ArrayBuffer.isView(code))
            return original.call(this, code, imports, ...rest);
        const start = performance.now();
        const job = original.call(this, code, imports, ...rest);
        totals.submitMs += performance.now() - start;
        totals.submitted++;
        totals.bytes += code.byteLength;
        job.then(() => {
            totals.resolved++;
            totals.latencyMs += performance.now() - start;
        }, () => totals.failed++);
        return job;
    };
})();
