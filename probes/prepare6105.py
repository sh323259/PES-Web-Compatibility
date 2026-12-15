"""Apply two default-off x87 experiments to a disposable v86 copy."""
from pathlib import Path

path = Path("build/phase6105/v86/src/rust/codegen.rs")
s = path.read_text(encoding="utf8")
start = s.index("fn gen_fpu_round_f64_by_precision_control(")
body = s.index("\n",start)+1
end = s.index("\n}",body)
before = s[body:end]
predicate = before[before.index("    if crate::jit::x87_pc_local_enabled()"):before.index("    ctx.builder.select();")]
rounding = before[before.index("    ctx.builder.demote_f64_to_f32();"):before.index("    ctx.builder.reinterpret_i64_as_f64();\n    ctx.builder.free_local_i64(rounded);")]
control = """
static mut EXP_MODE: u32 = 0;
static mut LAZY_SITES: u32 = 0;
static mut ALIAS_SITES: u32 = 0;

#[no_mangle]
pub fn trial_mode(mode: u32) {
    assert!(mode < 4);
    unsafe { EXP_MODE = mode; LAZY_SITES = 0; ALIAS_SITES = 0; }
}

#[no_mangle]
pub fn trial_status(index: u32) -> u32 {
    unsafe { match index { 0 => EXP_MODE, 1 => LAZY_SITES, _ => ALIAS_SITES } }
}
"""
# PC=00 takes the original 24-bit rounding path. Other modes use the original raw bits.
lazy = """
    if unsafe { EXP_MODE & 1 != 0 } {
        unsafe { LAZY_SITES += 1; }
        ctx.builder.reinterpret_f64_as_i64();
        let raw = ctx.builder.set_new_local_i64();
""" + predicate + """
        ctx.builder.if_i64();
        ctx.builder.get_local_i64(&raw);
        ctx.builder.reinterpret_i64_as_f64();
""" + rounding + """
        ctx.builder.free_local_i64(rounded);
        ctx.builder.else_();
        ctx.builder.get_local_i64(&raw);
        ctx.builder.block_end();
        ctx.builder.reinterpret_i64_as_f64();
        ctx.builder.free_local_i64(raw);
        return;
    }
"""
s = s[:start] + control + s[start:body] + lazy + s[body:]
pos = s.index("    let reversed", s.index("fn gen_fpu_relaxed_load_binop_operands_sti("))
s = s[:pos] + """
    if op_sti == 0 && unsafe { EXP_MODE & 2 != 0 } {
        unsafe { ALIAS_SITES += 1; }
        let bits = gen_fpu_load_relaxed_st_bits(ctx, 0, st0_addr);
        for _ in 0..2 {
            ctx.builder.get_local_i64(&bits.local);
            ctx.builder.reinterpret_i64_as_f64();
        }
        gen_free_fpu_bits(ctx, bits);
        return;
    }
""" + s[pos:]
guard = """    gen_fpu_relaxed_st_ok(ctx, sti, &op_addr);
    ctx.builder.and_i32();"""
pos = s.index(guard,s.index("pub fn gen_fpu_relaxed_binop_sti("))
s = s[:pos] + """    if sti != 0 || unsafe { EXP_MODE & 2 == 0 } {
        gen_fpu_relaxed_st_ok(ctx, sti, &op_addr);
        ctx.builder.and_i32();
    }""" + s[pos+len(guard):]
path.write_text(s,encoding="utf8")
