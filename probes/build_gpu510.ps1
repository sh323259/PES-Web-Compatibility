param([string]$Zig="zig.exe")
$ErrorActionPreference="Stop"
$PSNativeCommandUseErrorActionPreference=$true
$compiler=(Get-Command $Zig).Source
$inc=Join-Path (Split-Path $compiler) "lib/libc/include/any-windows-any"
New-Item -ItemType Directory -Force build/phase510/rom | Out-Null
& $compiler cc -target x86-windows-gnu -Os -nostdlib -isystem $inc '-Wl,--entry,start' '-Wl,/subsystem:windows' probes/gpu510.c -o build/phase510/rom/start.exe -lkernel32 -luser32 -lddraw -ld3d9
