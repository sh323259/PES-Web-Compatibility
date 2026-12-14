#requires -Version 7.4
param([switch]$Browser, [switch]$Tls, [switch]$Threads, [switch]$Integration, [switch]$Load, [switch]$Cpu, [switch]$Endurance, [switch]$Startup, [switch]$Delay, [switch]$Api419, [switch]$Loader420, [switch]$Loader422, [switch]$Lifetime423, [switch]$Snapshot424, [switch]$Overlay425, [switch]$Integrity426, [switch]$Preflight427, [switch]$Resource51, [string]$BottleShip='../bottleship-v080')
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Push-Location (Join-Path $PSScriptRoot '..')
try {
    python -m unittest discover -s tests -v
    python tools/inspect_installation.py --help | Out-Null
    if ($Resource51) {
        ./probes/build_resource51.ps1 -BottleShip $BottleShip
        node probes/check_resource51.cjs ../lab
    }
    if ($Preflight427) {
        $since427 = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        $Integrity426 = $Overlay425 = $Snapshot424 = $Lifetime423 = $Loader422 = $Api419 = $Integration = $true
    }
    if ($Snapshot424 -or $Overlay425 -or $Integrity426) {
        ./probes/build_snapshot424.ps1 -BottleShip $BottleShip
    }
    if ($Integrity426) {
        Push-Location $BottleShip
        try { bun.exe test tools/tests/savestate-load.test.ts tools/tests/savestate-slots.test.ts } finally { Pop-Location }
        node probes/check_snapshot424.cjs ../lab --integrity426
    }
    if ($Overlay425) {
        node probes/check_snapshot424.cjs ../lab --overlay425
        node probes/check_snapshot424.cjs ../lab --overlay425 --default-heap
    }
    if ($Snapshot424) {
        node probes/check_snapshot424.cjs ../lab
        node probes/check_snapshot424.cjs ../lab --default-heap
    }
    if ($Lifetime423) {
        ./probes/build_lifetime423.ps1 -BottleShip $BottleShip
        node probes/check_lifetime423.cjs ../lab
        Push-Location $BottleShip
        try { bun.exe test tools/tests/savestate-module-images.test.ts } finally { Pop-Location }
    }
    if ($Loader422) {
        ./probes/build_loader421.ps1 -BottleShip $BottleShip
        node probes/check_loader421.cjs ../lab
        python probes/report_loader421.py
        $Loader420 = $true
    }
    if ($Loader420) {
        ./probes/build_loader420.ps1 -BottleShip $BottleShip
        node probes/check_loader420.cjs ../lab
    }
    if ($Api419) {
        ./probes/build_api419.ps1 -BottleShip $BottleShip
        node probes/check_api419.cjs ../lab
    }
    if ($Load -or $Cpu -or $Endurance -or $Startup -or $Delay) { $Browser = $true }
    if ($Integration) { $Threads = $true }
    if ($Threads) { $Tls = $true }
    if ($Tls) { $Browser = $true }
    if ($Browser) {
        foreach ($name in 'init48','compat47','exit-49','wait-49','fault-49') {
            if (!(Test-Path "$BottleShip/public/$name.wgb")) { throw "Missing $name. See SETUP.md." }
        }
        Invoke-WebRequest 'http://127.0.0.1:5174/' -TimeoutSec 10 | Out-Null
        Push-Location $BottleShip
        try { bun.exe run typecheck } finally { Pop-Location }
        node probes/check_services.cjs ../lab --compat
        node probes/check_services.cjs ../lab --init
        try { node probes/check_diag49.cjs ../lab }
        finally { if (Test-Path build/diag49.json) { python probes/report_diag49.py } }
    }
    if ($Tls) {
        python -c "import pefile"
        ./probes/build_tls410.ps1 -BottleShip $BottleShip
        python probes/native410.py
        node probes/check_tls410.cjs ../lab
    }
    if ($Threads) {
        ./probes/build_thread4101.ps1 -BottleShip $BottleShip
        python probes/native410.py --threads
        node probes/check_tls410.cjs ../lab --threads
    }
    if ($Integration) {
        ./probes/build_integration411.ps1 -BottleShip $BottleShip
        node probes/check_integration411.cjs ../lab
    }
    if ($Load) {
        ./probes/build_load413.ps1
        python probes/run_load413.py ../lab
        python probes/report_load413.py
    }
    if ($Cpu) {
        ./probes/build_load413.ps1 -Cpu
        python probes/run_cpu414.py ../lab
        python probes/report_cpu414.py
    }
    if ($Endurance) {
        if (!$Cpu) { ./probes/build_load413.ps1 -Cpu }
        python probes/run_endurance415.py ../lab
        python probes/report_endurance415.py
    }
    if ($Startup) {
        bun.exe probes/check_scratch416.mjs ../bottleship-v080
        ./probes/build_load413.ps1 -Startup
        python probes/run_startup416.py ../lab
        python probes/report_startup416.py
    }
    if ($Delay) {
        $workerRoot = '../bottleship-v080/src/worker'
        if (!(Select-String -Path "$workerRoot/emulator.worker.ts" -SimpleMatch '__limitRepaint417' -Quiet) -or
            !(Select-String -Path "$workerRoot/core/scheduler/scheduler.ts" -SimpleMatch '__parkIdle417' -Quiet)) {
            throw 'Phase 4.17 runtime patch required. See SETUP.md.'
        }
        if (!$Startup) { ./probes/build_load413.ps1 -Startup }
        python probes/run_delay417.py ../lab
        python probes/report_delay417.py
    }
    if ($Preflight427) { python probes/report_preflight427.py $since427 }
    Write-Host "Verification passed (Browser=$Browser, TLS=$Tls, Threads=$Threads, Integration=$Integration, Load=$Load, Cpu=$Cpu, Endurance=$Endurance, Startup=$Startup, Delay=$Delay, Api419=$Api419, Loader420=$Loader420, Loader422=$Loader422, Lifetime423=$Lifetime423, Snapshot424=$Snapshot424, Overlay425=$Overlay425, Integrity426=$Integrity426, Preflight427=$Preflight427, Resource51=$Resource51)"
} finally { Pop-Location }
