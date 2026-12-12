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
import { dxtBlockBytes } from '../../backends/webgpu/shared/dxt';
import { isBC, pixelSize, transfer, validateFilter, UNAVAILABLE as NOT_AVAILABLE } from './surface-filter';

const DEFAULT = 0xffffffff;
const OUT_OF_MEMORY = 0x8007000e;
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
        const compressed = isBC(format);
        if (!destFormat || (!pixelSize(destFormat) && !isBC(destFormat)) ||
            (!pixelSize(format) && !compressed)) return NOT_AVAILABLE;
        const depth = level?.depth ?? 1;
        const dst = dstPtr ? region(dstPtr, volume) :
            {x:0, y:0, z:0, w:info.width, h:info.height, d:depth};
        if (!dst || dst.x+dst.w > info.width || dst.y+dst.h > info.height || dst.z+dst.d > depth)
            return INVALID;
        if (volume && (compressed || isBC(destFormat) || src.w !== dst.w || src.h !== dst.h || src.d !== dst.d))
            return NOT_AVAILABLE;
        const filterHr = validateFilter(filter,src.w,src.h,dst.w,dst.h);
        if (filterHr) return filterHr;
        if (isBC(destFormat)) {
            // A partial edge block belongs to this surface only at its right/bottom edge.
            if (format !== destFormat || src.w !== dst.w || src.h !== dst.h || key ||
                src.x%4 || src.y%4 || dst.x%4 || dst.y%4 ||
                (dst.w%4 && dst.x+dst.w !== info.width) || (dst.h%4 && dst.y+dst.h !== info.height))
                return NOT_AVAILABLE;
        }
        const unit = compressed ? 4 : 1;
        const bytes = compressed ? dxtBlockBytes(format) : pixelSize(format);
        const left = Math.floor(src.x/unit), top = Math.floor(src.y/unit);
        const right = Math.ceil((src.x+src.w)/unit), bottom = Math.ceil((src.y+src.h)/unit);
        if (pitch < right*bytes || (volume && slice < bottom*pitch)) return INVALID;
        const start = base + src.z*slice + top*pitch + left*bytes;
        const span = (src.d-1)*slice + (bottom-top-1)*pitch + (right-left)*bytes;
        if (start + span > mem.length || start + span > 0x100000000) return INVALID;
        if (Math.max(src.w,src.h,dst.w,dst.h) > 16384) return NOT_AVAILABLE;
        const rowBytes = isBC(destFormat) ? Math.ceil(dst.w/4)*dxtBlockBytes(destFormat) :
            dst.w*pixelSize(destFormat);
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
                const dstPitch = Mem.readUint32(tmp) ?? 0;
                const dstSlice = volume ? Mem.readUint32(tmp+4) ?? 0 : 0;
                if (ptr && data && dstPitch >= rowBytes && (dst.d === 1 || dstSlice >= dstPitch*dst.h)) {
                    for (let z = 0; z < dst.d; z++) {
                        result = transfer(data.subarray(z*slice),pitch,src,format,dst.w,dst.h,
                            destFormat,filter,key,(y,row) =>
                                Mem.writeBytes(ptr+z*dstSlice+y*dstPitch,row) === row.length);
                        if (result) break;
                    }
                }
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
