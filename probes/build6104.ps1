# Build only in an isolated copy. Run from the project root in PowerShell 7.
param([string]$Source='../bottleship-v080/vendor/v86',
      [string]$Zig='../lab/compiler/ziglang/zig.exe')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$zigPath=(Resolve-Path $Zig).Path

$oldPath=$env:PATH
$dir='build/phase6104/v86'
if(Test-Path $dir){throw 'Preserve the previous build separately before rebuilding.'}
New-Item -ItemType Directory $dir | Out-Null
Copy-Item "$Source/*" $dir -Recurse -Force
python probes/prepare6104.py
Push-Location $dir
try {
    $env:PATH="$HOME/.cargo/bin;$env:PATH"

    foreach($g in 'jit','interpreter','analyzer'){
        foreach($suffix in '','0f'){
            node "gen/generate_$g.js" --output-dir build/ --table "$g$suffix"
        }
    }
    node gen/generate_flag_contracts.js
    & $zigPath cc -target wasm32-freestanding -O3 -nostdlib -fvisibility=hidden -ffunction-sections -fdata-sections '-DZSTDLIB_VISIBILITY=' -c lib/zstd/zstddeclib.c -o build/zstddeclib.o
    cargo rustc --offline --release --target wasm32-unknown-unknown -- -C linker=tools/rust-lld-wrapper.cmd -C "link-args=--import-table --global-base=4096" -C "link-args=build/zstddeclib.o" -C target-feature=+bulk-memory,+multivalue,+simd128
    node tools/check-wasm-exports.mjs build/wasm32-unknown-unknown/release/v86.wasm
    node -e "const e=WebAssembly.Module.exports(new WebAssembly.Module(require('fs').readFileSync('build/wasm32-unknown-unknown/release/v86.wasm'))); for (const k of ['rank_target','rank_count']) if(!e.some(x=>x.name===k))throw Error(k)"
} finally {
    Pop-Location
    $env:PATH=$oldPath
}
