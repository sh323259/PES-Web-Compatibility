"""Instrument a disposable copy only. Group by the same primary as the v86 profiler."""
from pathlib import Path

ROOT = Path("build/phase6104/v86/src/rust")
COUNTERS = """
const RANKS: usize = 10;
static mut TARGETS: [u32; RANKS] = [0; RANKS];
static mut ACTIVE: usize = RANKS;
static mut COUNTS: [[u64; SIZE + ADDRKEY_COUNT]; RANKS] = [[0; SIZE + ADDRKEY_COUNT]; RANKS];

#[no_mangle]
pub fn rank_target(i: usize, entry: u32) {
    if i < RANKS { unsafe { TARGETS[i] = entry; COUNTS[i].fill(0); } }
}

#[no_mangle]
pub fn rank_count(i: usize, key: usize) -> f64 {
    if i >= RANKS || key >= SIZE + ADDRKEY_COUNT { return 0.0; }
    unsafe { COUNTS[i][key] as f64 }
}

pub fn select_primary(entry: u32) {
    unsafe {
        ACTIVE = RANKS;
        for i in 0..RANKS {
            if entry != 0 && TARGETS[i] == entry { ACTIVE = i; break; }
        }
    }
}
"""
EMIT = """
    unsafe {
        if ACTIVE < RANKS {
            builder.increment_fixed_i64(&mut COUNTS[ACTIVE][index as usize] as *mut _ as u32, 1);
            if instruction.is_mem && instruction.has_modrm {
                let k = SIZE + address6104 as usize;
                builder.increment_fixed_i64(&mut COUNTS[ACTIVE][k] as *mut _ as u32, 1);
            }
        }
    }
"""


def edit(file, marker, insertion):
    path = ROOT / file
    text = path.read_text(encoding="utf8")
    if text.count(marker) != 1 or insertion in text:
        raise ValueError(file)
    path.write_text(text.replace(marker, insertion + marker), encoding="utf8")


if __name__ == "__main__":
    edit("jit.rs", "    let mut index_for_addr = HashMap::new();",
         "    opstats::select_primary(entry_blocks.iter().copied().min().unwrap_or(0));\n")
    edit("opstats.rs", "pub fn gen_opstats(", COUNTERS)
    edit("opstats.rs", "    gen_addr_stat(builder, &instruction);", "    let address6104 = if instruction.is_mem && instruction.has_modrm { addr_key(&instruction) } else { 0 };\n")
    edit("opstats.rs", "}\n\npub fn record_opstat_compiled(", EMIT)
