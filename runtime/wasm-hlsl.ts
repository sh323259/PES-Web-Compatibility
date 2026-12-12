// SPDX-License-Identifier: MIT
// Optional local vkd3d-wasm 0182fc9c. The worker thunk needs synchronous results.
// Vite supplies an inline asset only when installed. No guest-controlled file access.
import { Mem } from '../../core/memory/mem-accessor';
import { Marshaler } from '../../core/memory/marshaler';

const assets = import.meta.glob<string>('./vkd3d-shader.wasm', {
    query: '?url&inline', import: 'default', eager: true,
});
interface Compiler {
    memory: WebAssembly.Memory;
    _initialize(): void;
    vkw_alloc(size: number): number;
    vkw_free(ptr: number): void;
    vkw_job(ptr: number, length: number): number;
    vkw_out(): number;
    vkw_out_size(): number;
    vkw_msgs(): number;
    vkw_msgs_size(): number;
}

let compiler: Compiler | undefined;
function instantiate(url: string): Compiler {
    if (!url.startsWith('data:') || !url.includes(';base64,')) throw Error('Missing inline WASM');
    const bytes = Uint8Array.from(atob(url.split(',')[1]), c => c.charCodeAt(0));
    const badFd = () => 8;
    const instance = new WebAssembly.Instance(new WebAssembly.Module(bytes), {
        env: { emscripten_notify_memory_growth() {} },
        wasi_snapshot_preview1: {
            proc_exit(status: number) { throw Error('compiler exit ' + status); },
            fd_read: badFd, fd_write: badFd, fd_seek: badFd, fd_close: badFd,
            environ_get: () => 0,
            environ_sizes_get(count: number, bytes: number) {
                const view = new DataView(api.memory.buffer);
                view.setUint32(count, 0, true);
                view.setUint32(bytes, 0, true);
                return 0;
            },
        },
    });
    const api = instance.exports as unknown as Compiler;
    api._initialize();
    return api;
}

type Result = { code?: Uint8Array; message: string };
function compile(api: Compiler, profile: string, entry: string, source: Uint8Array): Result {
    // vkw_job: target=0, profile, entry, empty defines, zero include files, sized source.
    const names = new TextEncoder().encode(profile + '\0' + entry + '\0\0');
    const size = 12 + names.length + source.length;
    const ptr = api.vkw_alloc(size);
    if (!ptr) throw Error('compiler allocation failed');
    try {
        const request = new Uint8Array(api.memory.buffer, ptr, size);
        request.fill(0, 0, 12 + names.length);
        request.set(names, 4);
        new DataView(request.buffer, ptr, size).setUint32(8 + names.length, source.length, true);
        request.set(source, 12 + names.length);
        const status = api.vkw_job(ptr, size);
        // Memory can grow during compilation. Copy output before the next call.
        const message = new TextDecoder().decode(new Uint8Array(api.memory.buffer,
            api.vkw_msgs(), Math.min(api.vkw_msgs_size(), 65536))).replace(/\0+$/, '');
        if (status !== 0) return { message: message || 'HLSL compilation failed' };
        const n = api.vkw_out_size();
        if (n < 8 || n % 4 || n > 4194304) throw Error('invalid shader length');
        const code = new Uint8Array(api.memory.buffer, api.vkw_out(), n).slice();
        const view = new DataView(code.buffer);
        if (view.getUint32(0, true) !== (profile === 'ps_3_0' ? 0xffff0300 : 0xfffe0300)
            || view.getUint32(n - 4, true) !== 0xffff) throw Error('invalid shader tokens');
        return { code, message };
    } finally {
        api.vkw_free(ptr);
    }
}

export function tryWasmShader(mem: Uint8Array, args: number[]): Result | null {
    const url = assets['./vkd3d-shader.wasm'];
    if (!url) return null;
    const [src, len, macros, include, entry, profile, flags] = args.map(n => n >>> 0);
    if (!entry || !profile || !len || len > 1048576 || macros || include || flags)
        return { message: 'Expected plain HLSL up to 1 MiB without flags, macros or include callbacks' };
    const stage = Marshaler.readString(mem, profile);
    const name = Marshaler.readString(mem, entry);
    if ((stage !== 'vs_3_0' && stage !== 'ps_3_0') || !/^[A-Za-z_]\w{0,254}$/.test(name))
        return { message: 'Expected vs_3_0 or ps_3_0 with a valid entry point' };
    const data = Mem.readBytes(src, len);
    if (!data) return { message: 'Invalid HLSL source range' };
    try {
        return compile(compiler ??= instantiate(url), stage, name,
            data[len - 1] === 0 ? data.subarray(0, -1) : data);
    } catch (error) {
        compiler = undefined;
        return { message: 'WASM HLSL: ' + String(error) };
    }
}
