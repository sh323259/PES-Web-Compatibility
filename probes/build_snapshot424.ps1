#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$runtime=(Resolve-Path $BottleShip).Path
$stage="build/snapshot424/$([guid]::NewGuid())"
$rom="$stage/rom"
New-Item -ItemType Directory -Force "$rom" | Out-Null
$include=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
$cc=@('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include,'probes/snapshot424.c','-lkernel32')
$dll=@('-shared','-Wl,--entry,DllMain@12')
zig.exe @cc @dll -DLEAF424 "-Wl,--out-implib,$stage/leaf.lib" -o "$rom/leaf424.dll"
foreach ($side in 'left','right') {
    zig.exe @cc @dll -DPARENT424 "$stage/leaf.lib" -o "$rom/${side}424.dll"
}
zig.exe @cc '-Wl,--entry,start' '-Wl,/subsystem:windows' -o "$rom/start.exe"
python -c "import pefile,sys; p=pefile.PE(sys.argv[1]);print(p.OPTIONAL_HEADER.ImageBase+next(x.address for x in p.DIRECTORY_ENTRY_EXPORT.symbols if x.name==b'phase424'))" "$rom/start.exe" |Set-Content build/snapshot424/phase.txt
bun.exe "$runtime/tools/make-wgb.ts" $rom "$runtime/public/snapshot424.wgb" --name snapshot424 --exe start.exe --os winxp --game-id "app:local.compat.snapshot424" --bpp 32 |Out-Null
