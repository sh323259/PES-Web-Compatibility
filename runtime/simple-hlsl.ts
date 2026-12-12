// SPDX-License-Identifier: MIT
// A deliberately small, strict SM3 compiler for single-return float4 shaders.
// Used only when the application's normal compiler cannot be loaded.
import { assembleShader } from './shader-asm';
import { Mem } from '../../core/memory/mem-accessor';
import { Marshaler } from '../../core/memory/marshaler';
import { createD3DXBufferFrom } from './buffer';
import type { Process } from '../../core/process';

type Stage = 'vs_3_0' | 'ps_3_0';

export function compileExpression(source: string, entry: string, stage: Stage): Uint32Array | null {
    // No implicit preprocessing, reflection, structs, free variables or control flow.
    const signature = /^\s*float4\s+([A-Za-z_]\w*)\s*\(\s*(?:float4\s+([A-Za-z_]\w*)\s*:\s*(\w+)\s*)?\)\s*:\s*(\w+)\s*\{\s*return\s+([^;{}]+);\s*\}\s*$/;
    const match = signature.exec(source);
    if (!match || match[1] !== entry) return null;
    const vertex = stage === 'vs_3_0';
    const arg = match[2], semantic = match[3]?.toLowerCase();
    const output = match[4].toLowerCase();
    if (!(vertex ? /^position0?$/ : /^color0?$/).test(output)) return null;
    if (arg && !(vertex ? /^position0?$/ : /^(color[01]?|texcoord[0-7]?)$/).test(semantic)) return null;
    const declarations: string[] = [stage];
    if (arg) declarations.push('dcl_' + semantic.replace(/0$/, '') + ' v0');
    if (vertex) declarations.push('dcl_position o0');
    const instructions: string[] = [];
    const tokens = match[5].match(/(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?[fF]?|[A-Za-z_]\w*|\S/g) ?? [];
    if (!tokens.length || tokens.length > 256) return null;
    let i = 0, temp = 0, constant = 0;
    function expect(symbol: string) {
        if (tokens[i++] !== symbol) throw new Error('Unsupported expression');
    }
    function value(): string {
        if (tokens[i] === '(') {
            i++;
            const result = sum();
            expect(')');
            return result;
        }
        if (arg && tokens[i] === arg) { i++; return 'v0'; }
        expect('float4');
        expect('(');
        const values: number[] = [];
        for (let j = 0; j < 4; j++) {
            if (j) expect(',');
            const sign = tokens[i] === '-' ? (i++, -1) : 1;
            const literal = tokens[i++];
            if (!literal || !/^[\d.]/.test(literal)) throw new Error('Expected number');
            const n = Math.fround(sign * Number(literal.replace(/[fF]$/, '')));
            if (!Number.isFinite(n)) throw new Error('Invalid number');
            values.push(n);
        }
        expect(')');
        const reg = 'c' + constant++;
        declarations.push('def ' + reg + ', ' + values.join(', '));
        return reg;
    }
    function emit(op: string, a: string, b: string): string {
        const reg = 'r' + temp++;
        instructions.push(op + ' ' + reg + ', ' + a + ', ' + b);
        return reg;
    }
    function product(): string {
        let a = value();
        while (tokens[i] === '*') { i++; a = emit('mul', a, value()); }
        return a;
    }
    function sum(): string {
        let a = product();
        while (tokens[i] === '+' || tokens[i] === '-') {
            const op = tokens[i++] === '+' ? 'add' : 'sub';
            a = emit(op, a, product());
        }
        return a;
    }
    try {
        const result = sum();
        if (i !== tokens.length || temp > 32) return null;
        instructions.push('mov ' + (vertex ? 'o0' : 'oC0') + ', ' + result);
        return assembleShader([...declarations, ...instructions].join('\n'));
    } catch { return null; }
}

export function trySimpleShader(process: Process, mem: Uint8Array, args: number[]): boolean {
    const [src, len, macros, include, entry, profile, flags, out, , table] = args;
    if (!out || !entry || !profile || !len || len > 8192 || macros || include || flags || table) return false;
    const stage = Marshaler.readString(mem, profile);
    if (stage !== 'vs_3_0' && stage !== 'ps_3_0') return false;
    const bytes = Mem.readBytes(src, len);
    if (!bytes) return false;
    const text = new TextDecoder().decode(bytes).replace(/\0$/, '');
    const compiled = compileExpression(text, Marshaler.readString(mem, entry), stage);
    if (!compiled) return false;
    const buffer = createD3DXBufferFrom(process, new Uint8Array(compiled.buffer));
    return !!buffer && Mem.writeUint32(out, buffer);
}
