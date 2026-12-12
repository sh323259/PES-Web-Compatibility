param([string]$BottleShip = '../bottleship-v080')
$ErrorActionPreference = 'Stop'
$runtime = (Resolve-Path -LiteralPath $BottleShip).Path
foreach ($case in 'exit','wait','fault') {
    $rom = Join-Path 'build' ([guid]::NewGuid().ToString() + '/rom')
    New-Item -ItemType Directory -Path $rom -Force | Out-Null
    $define = '-D' + $case.ToUpperInvariant() + '49'
    & zig.exe cc -target x86-windows-gnu -Os -nostdlib -isystem (Join-Path (Split-Path (Get-Command zig.exe).Source) "lib/libc/include/any-windows-any") $define '-Wl,--entry,start' '-Wl,/subsystem:windows' -o "$rom/test.exe" probes/diag49.c -lkernel32
    if ($LASTEXITCODE) { throw "Build failed $case" }
    & bun.exe "$runtime/tools/make-wgb.ts" $rom "$runtime/public/$case-49.wgb" --name "$case-49" --exe test.exe --os winxp --game-id "app:local.compat.$case-49" --bpp 32
    if ($LASTEXITCODE) { throw "Bundle failed $case" }
}
