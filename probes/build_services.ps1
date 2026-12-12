param(
    [string]$Zig = 'zig.exe',
    [string]$BottleShip = '../bottleship-v080',
    [switch]$WinHttp
)
$ErrorActionPreference = 'Stop'
$zigPath = (Get-Command $Zig).Source
$include = Join-Path (Split-Path $zigPath) 'lib/libc/include/any-windows-any'
$runtime = (Resolve-Path -LiteralPath $BottleShip).Path
$name = if ($WinHttp) { 'http' } else { 'services' }
$flags = @('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include)
$extra = if ($WinHttp) { @('-DCHECK_WINHTTP','-lwinhttp') } else { @() }
$stage = Join-Path 'build' ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path "$stage/rom" -Force | Out-Null
& $zigPath @flags '-Wl,--entry,DllMain@12' -shared probes/helper.c -o "$stage/probehelper.dll" -lkernel32
if ($LASTEXITCODE) { throw 'Helper DLL build failed' }
Copy-Item -LiteralPath "$stage/probehelper.dll" -Destination "$stage/rom/"
& $zigPath @flags '-Wl,--entry,start' '-Wl,/subsystem:windows' -o "$stage/rom/services.exe" probes/services.c -ld3d9 -ldinput8 -ldsound -luser32 -lkernel32 @extra
if ($LASTEXITCODE) { throw 'Service probe build failed' }
& bun.exe "$runtime/tools/make-wgb.ts" "$stage/rom" "$runtime/public/$name.wgb" --name $name --exe services.exe --os winxp --game-id "app:local.compat.$name" --bpp 32
if ($LASTEXITCODE) { throw 'Bundle creation failed' }
