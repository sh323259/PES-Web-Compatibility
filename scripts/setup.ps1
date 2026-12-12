#requires -Version 7.4
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Push-Location (Join-Path $PSScriptRoot '..')
try {
    foreach ($tool in 'git','python','bun.exe','zig.exe','node','npm.cmd') {
        Get-Command $tool -ErrorAction Stop | Out-Null
    }
    $runtime = '../bottleship-v080'
    $lab = '../lab'
    if ((Test-Path $lab) -and !(Test-Path "$lab/.pes-handoff")) {
        throw 'Existing ../lab is unmanaged. Use a fresh parent directory or follow SETUP.md.'
    }
    if (!(Test-Path $runtime)) {
        git clone --branch v0.8.0 --depth 1 --recurse-submodules --shallow-submodules https://github.com/jenissimo/bottleship.git $runtime
    }
    if (!(Test-Path "$runtime/.git") -or (git -C $runtime rev-parse HEAD) -ne '9da2590a0b38e8341c1d6e77ebc8227a4bee4eee') {
        throw 'Expected BottleShip v0.8.0. Use a fresh parent directory.'
    }
    if ((git -C $runtime submodule status vendor/v86) -notmatch '^ [0-9a-f]+ ') {
        throw 'Check vendor/v86 submodule. See SETUP.md.'
    }
    $stamp = "$runtime/.pes-handoff"
    $hash = (Get-FileHash runtime/integration.patch).Hash
    if (!(Test-Path $stamp)) {
        if (git -C $runtime status --porcelain) { throw 'Existing runtime has edits. See SETUP.md.' }
        python runtime/apply_graphics.py $runtime
        Set-Content $stamp $hash
    } elseif ((Get-Content $stamp -Raw).Trim() -ne $hash) {
        throw 'Patch changed. Prepare a fresh checkout.'
    }
    if (!(Test-Path $lab)) {
        New-Item -ItemType Directory $lab | Out-Null
        New-Item -ItemType File "$lab/.pes-handoff" | Out-Null
    }
    npm.cmd install --prefix $lab --ignore-scripts --no-audit --no-fund playwright-core@1.66.0 pngjs@7.0.0
    Push-Location $runtime
    try {
        bun.exe install --frozen-lockfile --ignore-scripts
        bun.exe run predev
    } finally { Pop-Location }
    ./probes/build_services.ps1 -Init
    ./probes/build_services.ps1 -Compat
    ./probes/build_diag49.ps1
    Write-Host 'Ready. Start Vite as described in SETUP.md, then run ./scripts/verify.ps1 -Browser'
} finally { Pop-Location }
