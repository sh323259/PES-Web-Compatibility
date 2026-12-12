#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$include=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
foreach ($variant in 'control','callbacks') {
    $dir="build/tls410/$variant"
    New-Item -ItemType Directory -Force "$dir/rom" | Out-Null
    $flags=@('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include)
    if ($variant -eq 'callbacks') { $flags+='-DCALLBACKS' }
    zig.exe @flags -DHELPER -shared '-Wl,--entry,DllMain@12' "-Wl,--out-implib,$dir/tls410.lib" probes/tls410.c -o "$dir/rom/tls410.dll" -lkernel32
    zig.exe @flags '-Wl,--entry,start' '-Wl,/subsystem:windows' probes/tls410.c "$dir/tls410.lib" -o "$dir/rom/start.exe" -lkernel32
    bun.exe "$BottleShip/tools/make-wgb.ts" "$dir/rom" "$BottleShip/public/$variant-410.wgb" --name "$variant-410" --exe start.exe --os winxp --game-id "app:local.compat.$variant-410" --bpp 32
}
