#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$runtime=(Resolve-Path $BottleShip).Path
$stage="build/lifetime423/$([guid]::NewGuid())"
$rom="$stage/rom"
New-Item -ItemType Directory -Force "$rom" | Out-Null
$include=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
$cc=@('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include,'probes/lifetime423.c','-lkernel32')
$dll=@('-shared','-Wl,--entry,DllMain@12')
zig.exe @cc @dll -DLEAF423 "-Wl,--out-implib,$stage/leaf.lib" -o "$rom/leaf423.dll"
zig.exe @cc @dll -DPARENT423 "$stage/leaf.lib" -o "$rom/first423.dll"
zig.exe @cc @dll -DPARENT423 "$stage/leaf.lib" -o "$rom/second423.dll"
zig.exe @cc @dll -DPARENT423 -DDENY423 "$stage/leaf.lib" -o "$rom/deny423.dll"
zig.exe @cc @dll -DTLS423 -o "$rom/tls423.dll"
zig.exe @cc @dll -DTLS423 -DDENY423 -o "$rom/failtls423.dll"
$results=[ordered]@{}
foreach ($case in 'shared','reject','stress','retry') {
    $define='-DRUN_'+$case.ToUpperInvariant()
    zig.exe @cc $define '-Wl,--entry,start' '-Wl,/subsystem:windows' -o "$rom/start.exe"
    $codes=foreach ($trial in 1,2) {
        $proc=Start-Process -WindowStyle Hidden -WorkingDirectory (Resolve-Path $rom).Path -FilePath (Resolve-Path "$rom/start.exe").Path -PassThru
        if (!$proc.WaitForExit(60000)) { $proc.Kill(); throw "Windows timeout $case" }
        $proc.ExitCode
    }
    Write-Output "$case $codes"
    $results[$case]=$codes
    $name="$case-423"
    bun.exe "$runtime/tools/make-wgb.ts" $rom "$runtime/public/$name.wgb" --name $name --exe start.exe --os winxp --game-id "app:local.compat.$name" --bpp 32 |Out-Null
}
$results | ConvertTo-Json | Set-Content build/lifetime423/native.json
