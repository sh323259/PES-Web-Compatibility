param([string]$BottleShip = '../bottleship-v080')
$ErrorActionPreference = 'Stop'
$runtime = (Resolve-Path -LiteralPath $BottleShip).Path
$include = Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
$stage = Join-Path 'build' ([guid]::NewGuid().ToString())
foreach ($case in 'name','ord','timer','legacy','modern') {
    $rom = "$stage/$case"
    New-Item -ItemType Directory -Path $rom -Force | Out-Null
    $define = '-D' + $case.ToUpperInvariant() + '419'
    $name = "$case-419"
    & zig.exe cc -target x86-windows-gnu -Os -nostdlib -isystem $include $define '-Wl,--entry,start' '-Wl,/subsystem:windows' -o "$rom/test.exe" probes/api419.c -lkernel32 -loleaut32 -liphlpapi
    if ($LASTEXITCODE) { throw "Build failed $case" }
    $proc = Start-Process -WindowStyle Hidden -FilePath (Resolve-Path "$rom/test.exe").Path -PassThru
    if (!$proc.WaitForExit(5000)) { $proc.Kill(); throw "Native timeout $case" }
    Write-Output "$case native $($proc.ExitCode)"
    if ($proc.ExitCode -ne 119) { throw "Native check failed $case" }
    & bun.exe "$runtime/tools/make-wgb.ts" $rom "$runtime/public/$name.wgb" --name $name --exe test.exe --os winxp --game-id "app:local.compat.$name" --bpp 32
    if ($LASTEXITCODE) { throw "Bundle failed $case" }
}
