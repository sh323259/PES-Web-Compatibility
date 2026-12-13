#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080',[switch]$Cpu,[switch]$Startup)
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
$cases=if ($Startup) {
    foreach ($mask in 3,5,6,7) {
        @{mask=$mask;name="start416-$mask";extra=@("-DWAIT414=-1")}
    }
} elseif ($Cpu) {
    foreach ($k in 0,300,750,1500) {
        foreach ($wait in 16,1) {
            @{mask=2;name="cpu414-$k-$wait";extra=@("-DCPU414_K=$k","-DWAIT414=$wait")}
        }
    }
    foreach ($mask in 2,7) {
        @{mask=$mask;name="paced414-$mask";extra=@("-DWAIT414=-1")}
    }
    foreach ($mask in 4,7) { @{mask=$mask;name="load413-$mask";extra=@()} }
} else {
    foreach ($mask in 0,1,2,4,7) { @{mask=$mask;name="load413-$mask";extra=@()} }
}
foreach ($case in $cases) {
    $mask=$case.mask
    $extra=$case.extra
    $name=$case.name
    zig.exe @flags @extra "-DLOAD413=$mask" '-Wl,--entry,start' '-Wl,/subsystem:windows' probes/services.c "$dir/helper.lib" -o "$dir/rom/start.exe" -ld3d9 -ldinput8 -ldsound -luser32 -lkernel32
    bun.exe "$BottleShip/tools/make-wgb.ts" "$dir/rom" "$BottleShip/public/$name.wgb" --name $name --exe start.exe --os winxp --game-id "app:local.compat.$name" --bpp 32
}
