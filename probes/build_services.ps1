param(
    [string]$Zig = 'zig.exe',
    [string]$BottleShip = '../bottleship-v080',
    [switch]$WinHttp,
    [switch]$Compat,
    [switch]$Init,
    [switch]$Textures,
    [switch]$Filters
)
$ErrorActionPreference = 'Stop'
$zigPath = (Get-Command $Zig).Source
$include = Join-Path (Split-Path $zigPath) 'lib/libc/include/any-windows-any'
$runtime = (Resolve-Path -LiteralPath $BottleShip).Path
if ($Init -and ($Compat -or $WinHttp -or $Textures -or $Filters)) { throw "Choose one variant" }
if ($Compat -and ($WinHttp -or $Textures -or $Filters)) { throw "Choose one variant" }
if (($Filters -and ($WinHttp -or $Textures)) -or ($Textures -and $WinHttp)) { throw 'Choose one probe variant' }
$name = if ($Init) { 'init48' } elseif ($Compat) { 'compat47' } elseif ($Filters) { 'filters' } elseif ($Textures) { 'textures' } elseif ($WinHttp) { 'http' } else { 'services' }
$flags = @('cc','-target','x86-windows-gnu','-Os','-nostdlib','-isystem',$include)
$extra = if ($Init) { @('-DCHECK_INIT','-DCHECK_WINHTTP','-lwinhttp','-ladvapi32') } elseif ($Compat) { @('-DCHECK_COMPAT','-DCHECK_WINHTTP','-lwinhttp','-lwinmm') } elseif ($Filters) { @('-DCHECK_TEXTURES','-DCHECK_FILTERS','-ld3dx9_43') } elseif ($Textures) { @('-DCHECK_TEXTURES','-ld3dx9_43') } elseif ($WinHttp) { @('-DCHECK_WINHTTP','-lwinhttp') } else { @() }
$stage = Join-Path 'build' ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path "$stage/rom" -Force | Out-Null
& $zigPath @flags '-Wl,--entry,DllMain@12' -shared probes/helper.c -o "$stage/probehelper.dll" -lkernel32
if ($LASTEXITCODE) { throw 'Helper DLL build failed' }
Copy-Item -LiteralPath "$stage/probehelper.dll" -Destination "$stage/rom/"
& $zigPath @flags '-Wl,--entry,start' '-Wl,/subsystem:windows' -o "$stage/rom/services.exe" probes/services.c -ld3d9 -ldinput8 -ldsound -luser32 -lkernel32 @extra
if ($LASTEXITCODE) { throw 'Service probe build failed' }
& bun.exe "$runtime/tools/make-wgb.ts" "$stage/rom" "$runtime/public/$name.wgb" --name $name --exe services.exe --os winxp --game-id "app:local.compat.$name" --bpp 32
if ($LASTEXITCODE) { throw 'Bundle creation failed' }
