#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$runtime=(Resolve-Path $BottleShip).Path
$stage="build/loader420/$([guid]::NewGuid())"
$rom="$stage/rom"
New-Item -ItemType Directory -Force "$rom/extra" | Out-Null
$include=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
$cc=@('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include,'probes/loader420.c','-lkernel32')
$dll=@('-shared','-Wl,--entry,DllMain@12')
zig.exe @cc @dll -DRECORDER "-Wl,--out-implib,$stage/log.lib" -o "$rom/log420.dll"
zig.exe @cc @dll -DSOURCE=1 "$stage/log.lib" -o "$rom/target420.dll"
zig.exe @cc @dll -DSOURCE=2 "$stage/log.lib" -o "$rom/extra/target420.dll"
zig.exe @cc @dll -DSOURCE=1 -DCASE420_REJECT "$stage/log.lib" -o "$rom/reject420.dll"
$results=[ordered]@{}
foreach ($case in 'bare','sub','absolute','repeat','missing','reject','retry') {
    $define='-DCASE420_'+$case.ToUpperInvariant()
    zig.exe @cc $define '-Wl,--entry,start' '-Wl,/subsystem:windows' "$stage/log.lib" -o "$rom/start.exe"
    $codes=foreach ($trial in 1,2) {
        $proc=Start-Process -WindowStyle Hidden -WorkingDirectory (Resolve-Path $rom).Path -FilePath (Resolve-Path "$rom/start.exe").Path -PassThru
        if (!$proc.WaitForExit(8000)) { $proc.Kill(); throw "Windows timeout $case" }
        $proc.ExitCode
    }
    Write-Output "$case $codes"
    $results[$case]=$codes
    $name="$case-420"
    bun.exe "$runtime/tools/make-wgb.ts" $rom "$runtime/public/$name.wgb" --name $name --exe start.exe --os winxp --game-id "app:local.compat.$name" --bpp 32 |Out-Null
}
$results | ConvertTo-Json | Set-Content build/loader420/native.json
