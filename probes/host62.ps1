param([Parameter(Mandatory)][int]$BrowserId, [Parameter(Mandatory)][string]$Folder)
$ErrorActionPreference = 'Stop'
$tree = Get-CimInstance Win32_Process -Filter "ParentProcessId=$BrowserId AND Name='msedge.exe'"
$gpu = ($tree | Where-Object {$_.CommandLine -match '--type=gpu-process'}).ProcessId
$renderer = (Get-Process -Id ($tree | Where-Object {$_.CommandLine -match '--type=renderer'}).ProcessId |
    Sort-Object WorkingSet64 -Descending | Select-Object -First 1).Id
$category = [System.Diagnostics.PerformanceCounterCategory]::new('GPU Engine')
$names = @($category.GetInstanceNames() | Where-Object {$_ -like "pid_${gpu}_*engtype_3D"})
if ($names.Count -ne 1) {throw 'Expected one Edge 3D engine'}
$luid = [Convert]::ToInt64(($names[0] -split '_')[4],16)
$model = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\DirectX\*' | Where-Object {$_.AdapterLuid -eq $luid}).Description
$engine = [System.Diagnostics.PerformanceCounter]::new('GPU Engine','Utilization Percentage',$names[0])
$clock = [Diagnostics.Stopwatch]::StartNew()
$log = Join-Path $Folder host.jsonl
New-Item -ItemType File -Path $log | Out-Null
$engine.NextValue() | Out-Null
function Read-HostMeters {
    $all = Get-Process -Name msedge
    $rest = $all | Where-Object {$_.Id -notin $tree.ProcessId -and $_.Id -ne $BrowserId}
    @($clock.Elapsed.TotalSeconds,(Get-Process -Id $renderer).CPU,(Get-Process -Id $gpu).CPU,
      [double]($rest | Measure-Object CPU -Sum).Sum)
}
$old = Read-HostMeters
while ((Get-Process -Id $BrowserId -ErrorAction SilentlyContinue) -and !(Test-Path (Join-Path $Folder stop))) {
    Start-Sleep -Milliseconds 1000
    if (!(Get-Process -Id $renderer -ErrorAction SilentlyContinue)) {break}
    $now = Read-HostMeters
    $dt = $now[0]-$old[0]
    $row = @{meterBytes=(Get-Item (Join-Path $Folder meter.jsonl)).Length; model=$model; gpu3D=$engine.NextValue(); seconds=$dt; elapsed=$now[0]}
    foreach ($i in 1..3) {
        $row[@('','renderer','gpuHost','otherEdge')[$i]] = ($now[$i]-$old[$i])/$dt
    }
    $old = $now
    $row | ConvertTo-Json -Compress | Add-Content -LiteralPath $log -Encoding utf8
}
$engine.Dispose()
