#requires -Version 7.4
param([string]$BottleShip="../bottleship-v080")
$ErrorActionPreference="Stop"
$PSNativeCommandUseErrorActionPreference=$true
$inc=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
$dir="build/phase51"
New-Item -ItemType Directory -Force "$dir/rom"|Out-Null
zig.exe rc /fo "$dir/sample.res" probes/resource51.rc
zig.exe cc -target x86-windows-gnu -Os -nostdlib -isystem $inc '-Wl,--entry,start' '-Wl,/subsystem:windows' probes/resource51.c "$dir/sample.res" -o "$dir/rom/start.exe" -lkernel32
$proc=Start-Process -WindowStyle Hidden -FilePath (Resolve-Path "$dir/rom/start.exe").Path -PassThru
if (!$proc.WaitForExit(5000)) { $proc.Kill(); throw "Windows timeout" }
$proc.ExitCode|Set-Content "$dir/native.json"
Write-Host ("Windows 0x{0:X}" -f $proc.ExitCode)
bun.exe "$BottleShip/tools/make-wgb.ts" "$dir/rom" "$BottleShip/public/resource51.wgb" --name resource51 --exe start.exe --os winxp --game-id app:local.compat.resource51 --bpp 32
