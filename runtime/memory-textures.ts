// SPDX-License-Identifier: MIT
// BottleShip v0.8.0, src/worker/modules/d3dx9/memory-textures.ts
import type { Process } from '../../core/process';
import type { ThunkImplementation } from '../../core/thunking/thunk-dispatcher';
import { Mem } from '../../core/memory/mem-accessor';
import { createGuestTexture, surfaceMeta, D3DERR_INVALIDCALL as INVALID } from '../d3d9/resource-registry';
import { createGuestCubeTexture } from '../d3d9/resources';
import { createGuestVolumeTexture } from '../d3d9/volume';
import { getVolumeLevel, volumeLevelParents, volumeTextureResources } from '../d3d9/volume-resources';
import { createTextureRequirementExports } from './texture-requirements';

const DEFAULT = 0xffffffff;
const NOT_AVAILABLE = 0x8876086a;
const OUT_OF_MEMORY = 0x8007000e;
const ARGB = 21, XRGB = 22, RGB565 = 23;
type Box = { x: number; y: number; z: number; w: number; h: number; d: number };

function region(ptr: number, volume: boolean): Box | null {
    if (!ptr) return null;
    const bytes = Mem.readBytes(ptr, volume ? 24 : 16);
    if (!bytes) return null;
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const at = (offset: number) => view.getInt32(offset, true);
    const x = at(0), y = at(4), z = volume ? at(16) : 0;
    const w = at(8)-x, h = at(12)-y, d = volume ? at(20)-z : 1;
    return x >= 0 && y >= 0 && z >= 0 && w > 0 && h > 0 && d > 0 ? {x,y,z,w,h,d} : null;
}

function pixelSize(format: number): number {
    return format === RGB565 ? 2 : format === ARGB || format === XRGB ? 4 : 0;
}

function copyPixels(src: Uint8Array, dstBase: number, box: Box, srcPitch: number, srcSlice: number,
                    dstPitch: number, dstSlice: number, from: number, to: number, key: number): number {
    const srcSize = pixelSize(from), dstSize = pixelSize(to);
    const length = box.w * dstSize;
    if (!dstBase || dstPitch < length || (box.d > 1 && dstSlice < dstPitch * box.h)) return INVALID;
    const view = new DataView(src.buffer, src.byteOffset, src.byteLength);
    const direct = from === to && !key;
    const line = new Uint8Array(direct ? 0 : length);
    const out = new DataView(line.buffer);
    for (let z = 0; z < box.d; z++) {
        for (let y = 0; y < box.h; y++) {
            const start = z * srcSlice + y * srcPitch;
            const dest = dstBase + z * dstSlice + y * dstPitch;
            if (!direct) {
                for (let x = 0; x < box.w; x++) {
                    const p = start + x * srcSize;
                    let color: number;
                    if (from === RGB565) {
                        const v = view.getUint16(p, true);
                        const r = v >>> 11, g = (v >>> 5) & 63, b = v & 31;
                        color = 0xff000000 | ((r << 3 | r >>> 2) << 16)
                            | ((g << 2 | g >>> 4) << 8) | (b << 3 | b >>> 2);
                    } else {
                        color = view.getUint32(p, true);
                        if (from === XRGB) color |= 0xff000000;
                    }
                    if (key && (color >>> 0) === key) color &= 0xffffff;
                    if (to === RGB565) {
                        out.setUint16(x * 2, (color >>> 8 & 0xf800) | (color >>> 5 & 0x7e0)
                            | (color >>> 3 & 31), true);
                    } else out.setUint32(x * 4, to === XRGB ? color | 0xff000000 : color, true);
                }
            }
            if (Mem.writeBytes(dest, direct ? src.subarray(start, start + length) : line) !== length)
                return INVALID;
        }
    }
    return 0;
}

export function createMemoryExports(process: Process): Record<string, ThunkImplementation> {
    const exports: Record<string, ThunkImplementation> = {};
    const check = createTextureRequirementExports();
    const create = (kind: 'Texture' | 'CubeTexture' | 'VolumeTexture'): ThunkImplementation =>
        (ctx, mem, args) => {
            const n = kind === 'Texture' ? 2 : kind === 'CubeTexture' ? 1 : 3;
            const values = args.map(v => v >>> 0);
            const [dev] = values;
            const [levels, usage, format, pool, result] = values.slice(n + 1);
            if (!result || !Mem.writeUint32(result, 0) || !dev || pool > 3) return INVALID;
            const scratch = process.memory.alloc(20, 'HEAP', 'rw') >>> 0;
            if (!scratch) return OUT_OF_MEMORY;
            try {
                const params = [...values.slice(1, n+1), levels, format];
                const ptrs = params.map((v, i) => {
                    const ptr = scratch + i*4;
                    Mem.writeUint32(ptr, v);
                    return ptr;
                });
                const flags = usage === DEFAULT ? 0 : usage;
                const hr = check['D3DXCheck' + kind + 'Requirements'](ctx, mem,
                    [dev, ...ptrs.slice(0, n+1), flags, ptrs[n+1], pool]);
                if (hr !== 0) return typeof hr === 'number' ? hr : INVALID;
                const dims = ptrs.map(p => Mem.readUint32(p) ?? 0);
                const mip = flags & 0x400 ? 0 : dims[n];
                const fmt = dims[n+1];
                if (n === 1) return createGuestCubeTexture(dev, dims[0], mip, flags, fmt, pool, result);
                if (n === 3) return createGuestVolumeTexture(dev, dims[0], dims[1], dims[2],
                    mip, flags, fmt, pool, result);
                return createGuestTexture(dev, dims[0], dims[1], mip, flags, fmt, pool, result);
            } finally { process.memory.free(scratch); }
        };

    const upload = (volume: boolean): ThunkImplementation => async (ctx, mem, args) => {
        const a = args.map(v => v >>> 0);
        const [target, , dstPtr, base, format, pitch] = a;
        const [srcPtr, filter, key] = a.slice(volume ? 8 : 7);
        const slice = volume ? a[6] : 0;
        const src = region(srcPtr, volume);
        if (!src || !base || !target) return INVALID;
        const parent = volume ? volumeLevelParents.get(target) : undefined;
        const meta = volume ? undefined : surfaceMeta.get(target);
        const level = parent ? getVolumeLevel(parent.texturePtr, parent.level) : null;
        const info = level ?? meta;
        if (!info) return INVALID;
        const destFormat = parent ? volumeTextureResources.get(parent.texturePtr)?.format : meta?.format;
        if (!destFormat || !pixelSize(destFormat) || !pixelSize(format)) return NOT_AVAILABLE;
        const depth = level?.depth ?? 1;
        const dst = dstPtr ? region(dstPtr, volume) :
            {x:0, y:0, z:0, w:info.width, h:info.height, d:depth};
        if (!dst || dst.x+dst.w > info.width || dst.y+dst.h > info.height || dst.z+dst.d > depth)
            return INVALID;
        // Equal-size copies only. Do not silently approximate scaling, sRGB or dithering.
        if (src.w !== dst.w || src.h !== dst.h || src.d !== dst.d ||
            (filter !== DEFAULT && (filter < 1 || filter > 5))) return NOT_AVAILABLE;
        const bytes = pixelSize(format);
        if (pitch < (src.x + src.w)*bytes || (volume && slice < (src.y+src.h)*pitch)) return INVALID;
        const start = base + src.z*slice + src.y*pitch + src.x*bytes;
        const span = (src.d-1)*slice + (src.h-1)*pitch + src.w*bytes;
        if (start + span > mem.length || start + span > 0x100000000) return INVALID;
        const api = process.getModule('d3d9')?.exports;
        const lock = api?.[volume ? 'IDirect3DVolume9_LockBox' : 'IDirect3DSurface9_LockRect'];
        const unlock = api?.[volume ? 'IDirect3DVolume9_UnlockBox' : 'IDirect3DSurface9_UnlockRect'];
        if (!lock || !unlock) return NOT_AVAILABLE;
        const tmp = process.memory.alloc(12, 'HEAP', 'rw') >>> 0;
        if (!tmp) return OUT_OF_MEMORY;
        try {
            const hr = await lock(ctx, mem, [target, tmp, dstPtr, 0]);
            if (hr !== 0) return typeof hr === 'number' ? hr : INVALID;
            let result = INVALID;
            try {
                const data = Mem.readBytes(start, span);
                const ptr = Mem.readUint32(tmp + (volume ? 8 : 4));
                if (ptr && data) result = copyPixels(data, ptr, dst, pitch, slice,
                    Mem.readUint32(tmp) ?? 0, volume ? Mem.readUint32(tmp+4) ?? 0 : 0, format, destFormat, key);
            } finally {
                const released = await unlock(ctx, mem, [target]);
                if (released !== 0) result = typeof released === 'number' ? released : INVALID;
            }
            return result;
        } finally { process.memory.free(tmp); }
    };
    exports['D3DXCreateTexture'] = create('Texture');
    exports['D3DXCreateCubeTexture'] = create('CubeTexture');
    exports['D3DXCreateVolumeTexture'] = create('VolumeTexture');
    exports['D3DXLoadSurfaceFromMemory'] = upload(false);
    exports['D3DXLoadVolumeFromMemory'] = upload(true);
    return exports;
}
