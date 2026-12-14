async () => {
    const path = "/src/worker/core/worker-time-accounting.ts";
    const url = performance.getEntriesByType("resource").find(e => e.name.split("?")[0] === location.origin + path)?.name;
    const { workerTime: ledger } = await import(url || path);
    let queue, info, active, tickStart = null;
    const device = GPUAdapter.prototype.requestDevice;
    GPUAdapter.prototype.requestDevice = async function(...args) {
        const d = await device.apply(this, args);
        const {vendor, architecture, description} = this.info;
        info = {vendor, architecture, description};
        queue = d.queue;
        return d;
    };
    const enter = ledger.noteTickEnter, exit = ledger.noteTickExit;
    ledger.noteTickEnter = function(...args) {
        tickStart = performance.now();
        return enter.apply(this, args);
    };
    ledger.noteTickExit = function(...args) {
        exit.apply(this, args);
        tickStart = null;
    };
    const submit = GPUQueue.prototype.submit;
    GPUQueue.prototype.submit = function(...args) {
        queue = this;
        if (!globalThis.__api62) return submit.apply(this, args);
        const start = performance.now();
        const result = submit.apply(this, args);
        active.submitMs += performance.now() - start;
        active.submits++;
        return result;
    };
    function api(name, start) {
        const dt = performance.now() - start;
        const group = name.startsWith("d3d9:") ? (name.endsWith("_Present") ? "swap" : "draw") : "other";
        active[group] += dt;
        active.calls++;
        if (tickStart === null) active.outside += dt;
    }
    let pending = false;
    globalThis.__frame61 = () => {
        if (!active || active.frames.length >= 5000) return;
        const t = performance.now();
        const s = ledger.snapshot();
        const frame = [t, s.inTickMs + (tickStart === null ? 0 : t - tickStart),
            s.nonTickMs.present, s.nonTickMs.message, s.ticks, s.requestedSleepMs,
            active.swap, active.draw, active.other, active.calls, active.outside,
            active.submitMs, active.submits, null];
        active.frames.push(frame);
        if (queue && !pending && globalThis.__api62) {
            pending = true;
            queue.onSubmittedWorkDone().then(() => {frame[13] = performance.now() - t;},
                () => {frame[13] = -1;}).finally(() => {pending = false;});
        }
    };
    globalThis.__mode62 = mode => {
        const prev = active;
        active = {mode, frames:[], swap:0, draw:0, other:0, calls:0, outside:0, submitMs:0, submits:0};
        globalThis.__api62 = mode === "detail" ? api : null;
        return {info, prev};
    };
    globalThis.__mode62("off");
}
