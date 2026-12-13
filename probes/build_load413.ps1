#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$include=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
$dir='build/phase413'
New-Item -ItemType Directory -Force "$dir/rom" | Out-Null
$flags=@('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include,'-DINTEGRATED','-DSOAK412')
zig.exe @flags -DHELPER -shared '-Wl,--entry,DllMain@12' "-Wl,--out-implib,$dir/helper.lib" probes/thread4101.c -o "$dir/rom/helper411.dll" -lkernel32
@'
from pathlib import Path
import struct
with Path("build/phase413/rom/stream.bin").open("wb") as stream:
    block = bytearray(524288)
    for k in range(256):
        for i in [*range(0,524288,4096),524284]:
            struct.pack_into("<I",block,i,k*524288+i)
        stream.write(block)
'@ | python -
foreach ($mask in 0,1,2,4,7) {
    zig.exe @flags "-DLOAD413=$mask" '-Wl,--entry,start' '-Wl,/subsystem:windows' probes/services.c "$dir/helper.lib" -o "$dir/rom/start.exe" -ld3d9 -ldinput8 -ldsound -luser32 -lkernel32
    bun.exe "$BottleShip/tools/make-wgb.ts" "$dir/rom" "$BottleShip/public/load413-$mask.wgb" --name "load413-$mask" --exe start.exe --os winxp --game-id "app:local.compat.load413-$mask" --bpp 32
}
