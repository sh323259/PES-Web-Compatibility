// SPDX-License-Identifier: MIT
// D3DX9 surface transfers. Offsets in the source descriptor are in texels.
// For DXT the input byte view starts at the block containing the first texel.
import { decodeDxtToRgba, dxtBlockBytes, D3DFMT_DXT1, D3DFMT_DXT3, D3DFMT_DXT5 } from '../../backends/webgpu/shared/dxt';
import { resolveTextureInfo, D3DERR_INVALIDCALL as INVALID } from '../d3d9/resource-registry';

export const UNAVAILABLE = 0x8876086a;
const DEFAULT = 0xffffffff;
const ARGB = 21, XRGB = 22, RGB565 = 23;
const NONE = 1, POINT = 2, LINEAR = 3, TRIANGLE = 4, BOX = 5;
const DITHER = 0x80000;
const bayer = [0,8,2,10, 12,4,14,6, 3,11,1,9, 15,7,13,5];
const MIRROR_U = 0x10000, MIRROR_V = 0x20000, MIRROR = 0x70000;
type Rect = { x: number; y: number; w: number; h: number };
type WriteRow = (y: number, bytes: Uint8Array) => boolean;

export function isBC(fmt: number): boolean {
    return fmt === D3DFMT_DXT1 || fmt === D3DFMT_DXT3 || fmt === D3DFMT_DXT5;
}
export function pixelSize(fmt: number): number {
    return fmt === RGB565 ? 2 : fmt === ARGB || fmt === XRGB ? 4 : 0;
}

export function validateFilter(flags: number, sw: number, sh: number, dw: number, dh: number): number {
    if (flags === DEFAULT) return 0;
    const mode = flags & 0xffff;
    if (mode < NONE || mode > BOX) return INVALID;
    if (flags & ~(DITHER | MIRROR | 0xffff)) return UNAVAILABLE;
    const half = (s: number, d: number) => s === 2*d || (s === 1 && d === 1);
    if (mode === BOX && (sw !== dw || sh !== dh) && (!half(sw,dw) || !half(sh,dh))) return UNAVAILABLE;
    return 0;
}

// A row is always consumed synchronously. Keep only one four-row strip of
// decoded DXT texels, even for large padded surfaces or non-aligned crops.
function reader(src: Uint8Array, pitch: number, rect: Rect, format: number, key: number) {
    const bc = isBC(format);
    const view = new DataView(src.buffer, src.byteOffset, src.byteLength);
    const skipX = rect.x % 4, skipY = rect.y % 4;
    const width = skipX + rect.w;
    const strip = new Uint8Array(bc ? width * 16 : 0);
    const pixels = new DataView(strip.buffer);
    let cached = -1;
    return (y: number, row: Uint32Array) => {
        const sy = skipY + y;
        const block = Math.floor(sy / 4);
        if (bc && cached !== block) {
            decodeDxtToRgba(format, src.subarray(block * pitch), pitch, width, 4, strip);
            cached = block;
        }
        for (let x = 0; x < rect.w; x++) {
            let c: number;
            if (bc) {
                const v = pixels.getUint32(((sy % 4)*width + skipX + x)*4, true);
                c = (v & 0xff00ff00) | (v & 255) << 16 | (v >>> 16 & 255);
            } else if (format === RGB565) {
                const v = view.getUint16(y*pitch + x*2, true);
                const r = v >>> 11, g = v >>> 5 & 63, b = v & 31;
                c = 0xff000000 | (r << 3 | r >>> 2) << 16 | (g << 2 | g >>> 4) << 8 | (b << 3 | b >>> 2);
            } else {
                c = view.getUint32(y*pitch + x*4, true);
                if (format === XRGB) c |= 0xff000000;
            }
            row[x] = key && (c >>> 0) === key ? c & 0xffffff : c;
        }
    };
}

type Tap = { index: number; weight: number };
function taps(i: number, src: number, dst: number, mode: number, mirror: boolean): Tap[] {
    if (mode === NONE || src === dst) return i < src ? [{index:i, weight:1}] : [];
    const center = (i + .5) * src / dst;
    if (mode === POINT) return [{index:Math.floor(center), weight:1}];
    if (mode === BOX) return [{index:2*i, weight:.5}, {index:2*i+1, weight:.5}];
    // Approximate TRIANGLE with a normalized tent widened for minification.
    const radius = mode === LINEAR ? 1 : Math.max(1, src/dst);
    const result: Tap[] = [];
    let total = 0;
    for (let x = Math.ceil(center-.5-radius); x < center-.5+radius; x++) {
        const weight = radius - Math.abs(x+.5-center);
        if (weight <= 0) continue;
        const wrapped = (x + 2*src) % (2*src);
        const index = mirror && wrapped >= src ? 2*src-1-wrapped : wrapped % src;
        result.push({index,weight});
        total += weight;
    }
    for (const t of result) t.weight /= total;
    return result;
}

// Fast paths for the common 32-bit uploads. Do not retain views across
// transfers: the source may refer to movable guest memory. A single output
// scanline is reused; write() has the same synchronous contract as below.
function transfer32(src: Uint8Array, pitch: number, sw: number, sh: number,
    dw: number, dh: number, xrgb: boolean, flags: number, write: WriteRow): number {
    const mode = flags & 0xffff;
    const alpha = xrgb ? 0xff000000 : 0;
    const line = new Uint8Array(dw*4);
    const out = new DataView(line.buffer);
    const input = new DataView(src.buffer,src.byteOffset,src.byteLength);
    if (mode === NONE) {
        const n = 4*Math.min(dw,sw);
        if (xrgb) for (let i=3; i<line.length; i+=4) line[i]=255;
        for (let y=0; y<dh; y++) {
            if (y<sh) line.set(src.subarray(y*pitch,y*pitch+n));
            else if (y===sh) line.fill(0,0,n);
            if (xrgb) for (let i=3; i<n; i+=4) line[i]=255;
            if (!write(y,line)) return INVALID;
        }
        return 0;
    }
    if (mode === POINT) {
        const offsets = new Uint32Array(dw);
        for (let x=0;x<dw;x++) offsets[x]=4*Math.floor((x+.5)*sw/dw);
        let previous=-1;
        for (let y=0;y<dh;y++) {
            const row=pitch*Math.floor((y+.5)*sh/dh);
            if (row!==previous) {
                for (let x=0;x<dw;x++) out.setUint32(4*x, input.getUint32(row+offsets[x],true)|alpha,true);
                previous=row;
            }
            if (!write(y,line)) return INVALID;
        }
        return 0;
    }
    if (mode === BOX) {
        // Average pairs of independent 8-bit channels in 16-bit lanes.
        // Bias each sum by 2 to match Math.round(sum / 4).
        const step=sw===dw?4:8, rowStep=sh===dh?0:pitch;
        for (let y=0;y<dh;y++) {
            let i=y*(pitch+rowStep);
            for (let x=0;x<dw;x++,i+=step) {
                const j=i+step-4;
                const a=input.getUint32(i,true), b=input.getUint32(j,true);
                const c=input.getUint32(i+rowStep,true), d=input.getUint32(j+rowStep,true);
                const mask=0x00ff00ff;
                const lo=(a&mask)+(b&mask)+(c&mask)+(d&mask)+0x20002;
                const hi=(a>>>8&mask)+(b>>>8&mask)+(c>>>8&mask)+(d>>>8&mask)+0x20002;
                out.setUint32(4*x,(lo>>>2&mask)|((hi>>>2&mask)<<8)|alpha,true);
            }
            if (!write(y,line)) return INVALID;
        }
        return 0;
    }
    // LINEAR: precompute the two horizontal offsets and weights per column.
    // Keep the original multiply/add order, including at wrap boundaries.
    const left = new Uint32Array(dw), right = new Uint32Array(dw);
    const weight = new Float64Array(dw*2);
    for (let x=0;x<dw;x++) {
        const pair=taps(x,sw,dw,LINEAR,!!(flags&MIRROR_U));
        left[x]=4*pair[0].index;
        right[x]=4*(pair[1] ?? pair[0]).index;
        weight[2*x]=pair[0].weight;
        weight[2*x+1]=pair[1]?.weight ?? 0;
    }
    for (let y=0;y<dh;y++) {
        const pair=taps(y,sh,dh,LINEAR,!!(flags&MIRROR_V));
        const top=pitch*pair[0].index, bottom=pitch*(pair[1] ?? pair[0]).index;
        const v=pair[0].weight, v2=pair[1]?.weight ?? 0;
        for (let x=0;x<dw;x++) {
            const u=weight[2*x], u2=weight[2*x+1], a=u*v, b=u2*v, c=u*v2, d=u2*v2;
            const l=left[x], r=right[x];
            for (let k=0;k<4;k++) {
                line[4*x+k]=Math.round(src[top+l+k]*a+src[top+r+k]*b+
                    src[bottom+l+k]*c+src[bottom+r+k]*d);
            }
            if (xrgb) line[4*x+3]=255;
        }
        if (!write(y,line)) return INVALID;
    }
    return 0;
}

export function transfer(src: Uint8Array, pitch: number, rect: Rect, from: number,
    dw: number, dh: number, to: number, flags: number, key: number, write: WriteRow): number {
    const same = rect.w === dw && rect.h === dh;
    if (same && from === to && !key) {
        const count = isBC(to) ? Math.ceil(dh/4) : dh;
        const bytes = isBC(to) ? Math.ceil(dw/4)*dxtBlockBytes(to) : dw*pixelSize(to);
        for (let y = 0; y < count; y++)
            if (!write(y, src.subarray(y*pitch, y*pitch+bytes))) return INVALID;
        return 0;
    }
    // Expand the sentinel before testing modifier bits (especially MIRROR).
    if (flags === DEFAULT) flags = TRIANGLE | DITHER;
    const mode = flags & 0xffff;
    if (!same && !key && (from === ARGB || from === XRGB) && (to === ARGB || to === XRGB)
        && (mode === POINT || mode === BOX || mode === LINEAR || (mode === NONE && from === ARGB))) {
        return transfer32(src,pitch,rect.w,rect.h,dw,dh,from === XRGB || to === XRGB,flags,write);
    }
    const dither = to === RGB565 && !!(flags & DITHER);
    const read = reader(src,pitch,rect,from,key);
    const row = new Uint32Array(rect.w);
    const line = new Uint8Array(dw*pixelSize(to));
    const out = new DataView(line.buffer);
    const encode = (x: number, y: number, c: number) => {
        if (dither) {
            const bias = (bayer[(y & 3)*4 + (x & 3)] + .5)/16;
            const r = Math.floor((c >>> 16 & 255)*31/255 + bias);
            const g = Math.floor((c >>> 8 & 255)*63/255 + bias);
            const b = Math.floor((c & 255)*31/255 + bias);
            out.setUint16(x*2, r << 11 | g << 5 | b, true);
        } else if (to === RGB565) {
            out.setUint16(x*2, (c >>> 8 & 0xf800) | (c >>> 5 & 0x7e0) | (c >>> 3 & 31), true);
        } else out.setUint32(x*4, to === XRGB ? c | 0xff000000 : c, true);
    };
    if (same) {
        for (let y = 0; y < dh; y++) {
            read(y,row);
            for (let x = 0; x < dw; x++) encode(x,y,row[x]);
            if (!write(y,line)) return INVALID;
        }
        return 0;
    }
    const xs = Array.from({length:dw}, (_,x) => taps(x,rect.w,dw,mode,!!(flags & MIRROR_U)));
    const sums = new Float64Array(dw*4);
    let buffered = -1;
    for (let y = 0; y < dh; y++) {
        sums.fill(0);
        for (const v of taps(y,rect.h,dh,mode,!!(flags & MIRROR_V))) {
            if (buffered !== v.index) {
                read(v.index,row);
                buffered = v.index;
            }
            for (let x = 0; x < dw; x++) {
                for (const u of xs[x]) {
                    const c = row[u.index], w = u.weight * v.weight;
                    sums[x*4] += (c & 255)*w;
                    sums[x*4+1] += (c >>> 8 & 255)*w;
                    sums[x*4+2] += (c >>> 16 & 255)*w;
                    sums[x*4+3] += (c >>> 24)*w;
                }
            }
        }
        for (let x = 0; x < dw; x++) {
            const i = x*4;
            encode(x,y, Math.round(sums[i]) | Math.round(sums[i+1]) << 8 |
                Math.round(sums[i+2]) << 16 | Math.round(sums[i+3]) << 24);
        }
        if (!write(y,line)) return INVALID;
    }
    return 0;
}

// Explicit D3DXFilterTexture calls only. Keep the loader's internal bridge intact.
export function filterLevels(texture: number, level: number, flags: number): number {
    const info = resolveTextureInfo(texture);
    if (level === DEFAULT) level = 0;
    if (!info || level >= info.meta.levels) return INVALID;
    const {device,meta} = info;
    const fmt = meta.format;
    if (meta.isCube || !pixelSize(fmt)) return UNAVAILABLE;
    if (flags === DEFAULT) {
        const pow2 = (n: number) => (n & (n-1)) === 0;
        flags = pow2(meta.width) && pow2(meta.height) ? BOX : BOX | DITHER;
    }
    const check = validateFilter(flags,1,1,1,1);
    if (check) return check;
    if (level + 1 === meta.levels) return 0;
    let current = device.getTextureLevelPixels(texture,level);
    if (!current) return INVALID;
    while (++level < meta.levels) {
        const {width:w,height:h,pitch,data} = current;
        const width = Math.max(w >>> 1,1), height = Math.max(h >>> 1,1);
        const dstPitch = width*pixelSize(fmt);
        if (pitch < w*pixelSize(fmt) || data.length < (h-1)*pitch+w*pixelSize(fmt)) return INVALID;
        const next = new Uint8Array(dstPitch*height);
        const hr = transfer(data,pitch,{x:0,y:0,w,h},fmt,width,height,fmt,flags,0,
            (y,line) => { next.set(line,y*dstPitch); return true; });
        if (hr || !device.setTextureLevelPixels(texture,level,next,dstPitch)) return hr || INVALID;
        current = {data:next,width,height,pitch:dstPitch};
    }
    return 0;
}
