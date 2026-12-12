#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$include=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
foreach ($variant in 'thread','sync','noimport','empty','emptybare') {
    $dir="build/thread4101/$variant"
    New-Item -ItemType Directory -Force "$dir/rom" | Out-Null
    $flags=@('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include)
    if ($variant -eq 'sync') {
        zig.exe @flags '-Wl,--entry,start' '-Wl,/subsystem:windows' probes/sync4101.c -o "$dir/rom/start.exe" -lkernel32
    } else {
        $src='probes/thread4101.c'
        if ($variant -ne 'thread') {
            $src='probes/tls410.c'
            $flags+='-DCALLBACKS'
            if ($variant -in 'noimport','emptybare') { $flags+='-DNOIMPORT' }
            if ($variant -in 'empty','emptybare') { $flags+='-DEMPTY_DLL_TLS' }
        }
        zig.exe @flags -DHELPER -shared '-Wl,--entry,DllMain@12' "-Wl,--out-implib,$dir/tls410.lib" $src -o "$dir/rom/tls410.dll" -lkernel32
        zig.exe @flags '-Wl,--entry,start' '-Wl,/subsystem:windows' $src "$dir/tls410.lib" -o "$dir/rom/start.exe" -lkernel32
    }
    bun.exe "$BottleShip/tools/make-wgb.ts" "$dir/rom" "$BottleShip/public/$variant-4101.wgb" --name "$variant-4101" --exe start.exe --os winxp --game-id "app:local.compat.$variant-4101" --bpp 32
}
