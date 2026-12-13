#requires -Version 7.4
param([string]$BottleShip='../bottleship-v080')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$runtime=(Resolve-Path $BottleShip).Path
$stage="build/loader421/$([guid]::NewGuid())"
$rom="$stage/rom"
New-Item -ItemType Directory -Force "$rom/extra" | Out-Null
$include=Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
$cc=@('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include,'probes/loader421.c','-lkernel32')
$dll=@('-shared','-Wl,--entry,DllMain@12')
zig.exe @cc @dll -DRECORDER "-Wl,--out-implib,$stage/log.lib" -o "$rom/log421.dll"
zig.exe @cc @dll -DROLE421=1 "$stage/log.lib" "-Wl,--out-implib,$stage/leaf.lib" -o "$rom/leaf421.dll"
zig.exe @cc @dll -DROLE421=5 "$stage/log.lib" -o "$rom/extra/leaf421.dll"
zig.exe @cc @dll -DROLE421=2 "$stage/log.lib" "$stage/leaf.lib" -o "$rom/parent421.dll"
$results=[ordered]@{}
foreach ($case in 'refs','reload','chain','pin','reverse','directfail','childfail','parentfail','both') {
    $define='-DTEST_'+$case.ToUpperInvariant()
    zig.exe @cc $define '-Wl,--entry,start' '-Wl,/subsystem:windows' "$stage/log.lib" -o "$rom/start.exe"
    $codes=foreach ($trial in 1,2) {
        $proc=Start-Process -WindowStyle Hidden -WorkingDirectory (Resolve-Path $rom).Path -FilePath (Resolve-Path "$rom/start.exe").Path -PassThru
        if (!$proc.WaitForExit(8000)) { $proc.Kill(); throw "Windows timeout $case" }
        $proc.ExitCode
    }
    Write-Output "$case $codes"
    $results[$case]=$codes
    $name="$case-421"
    bun.exe "$runtime/tools/make-wgb.ts" $rom "$runtime/public/$name.wgb" --name $name --exe start.exe --os winxp --game-id "app:local.compat.$name" --bpp 32 |Out-Null
}
$results | ConvertTo-Json | Set-Content build/loader421/native.json
