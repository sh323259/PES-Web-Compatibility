#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080',[switch]$Soak)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$include=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
$name=if ($Soak) { 'soak412' } else { 'integration411' }
$dir=if ($Soak) { 'build/phase412' } else { 'build/phase411' }
New-Item -ItemType Directory -Force "$dir/rom" | Out-Null
$flags=@('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include,'-DINTEGRATED')
if ($Soak) { $flags+='-DSOAK412' }
zig.exe @flags -DHELPER -shared '-Wl,--entry,DllMain@12' "-Wl,--out-implib,$dir/helper.lib" probes/thread4101.c -o "$dir/rom/helper411.dll" -lkernel32
zig.exe @flags '-Wl,--entry,start' '-Wl,/subsystem:windows' probes/services.c "$dir/helper.lib" -o "$dir/rom/start.exe" -ld3d9 -ldinput8 -ldsound -luser32 -lkernel32
bun.exe "$BottleShip/tools/make-wgb.ts" "$dir/rom" "$BottleShip/public/$name.wgb" --name $name --exe start.exe --os winxp --game-id "app:local.compat.$name" --bpp 32
