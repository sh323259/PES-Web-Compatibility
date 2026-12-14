# Build only in an isolated copy. Run from the project root in PowerShell 7.
param([string]$Source='../bottleship-v080/vendor/v86',
      [string]$Zig='../lab/compiler/ziglang/zig.exe')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$zigPath=(Resolve-Path $Zig).Path
$patch=(Resolve-Path runtime/simd64.patch).Path
$oldPath=$env:PATH
$dir='build/phase64/v86'
if(Test-Path $dir){throw 'Preserve the previous build separately before rebuilding.'}
New-Item -ItemType Directory $dir | Out-Null
Copy-Item "$Source/*" $dir -Recurse -Force
Push-Location $dir
try {
    $env:PATH="$HOME/.cargo/bin;$env:PATH"
    git apply --no-index --check $patch
    git apply --no-index $patch
    foreach($g in 'jit','interpreter','analyzer'){
        foreach($suffix in '','0f'){
            node "gen/generate_$g.js" --output-dir build/ --table "$g$suffix"
        }
    }
    node gen/generate_flag_contracts.js
    & $zigPath cc -target wasm32-freestanding -O3 -nostdlib -fvisibility=hidden -ffunction-sections -fdata-sections '-DZSTDLIB_VISIBILITY=' -c lib/zstd/zstddeclib.c -o build/zstddeclib.o
    cargo rustc --offline --release --target wasm32-unknown-unknown -- -C linker=tools/rust-lld-wrapper.cmd -C "link-args=--import-table --global-base=4096" -C "link-args=build/zstddeclib.o" -C target-feature=+bulk-memory,+multivalue,+simd128
    node tools/check-wasm-exports.mjs build/wasm32-unknown-unknown/release/v86.wasm
} finally {
    Pop-Location
    $env:PATH=$oldPath
}
python probes/oracle64.py
$inc=Join-Path (Split-Path $zigPath) "lib/libc/include/any-windows-any"
& $zigPath cc -target x86-windows-gnu -msse2 -Os -nostdlib -isystem $inc '-Wl,--entry,start' '-Wl,/subsystem:windows' build/phase64/shuffle.c -o build/phase64/rom/start.exe -lkernel32
