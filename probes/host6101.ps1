param([int]$GpuId,[string]$Folder)
$ErrorActionPreference='Stop'
$meters=@{}
$models=@{}
foreach($cat in 'GPU Engine','GPU Process Memory'){
    $names=([Diagnostics.PerformanceCounterCategory]::new($cat)).GetInstanceNames()
    foreach($name in $names){
        if($name -notlike "pid_${GpuId}_*"){continue}
        $luid=[Convert]::ToInt64(($name -split '_')[4],16)
        if(!$models.ContainsKey($luid)){
            $models[$luid]=(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\DirectX\*' | Where-Object {$_.AdapterLuid -eq $luid} | Select-Object -First 1).Description
        }
        if($cat -eq 'GPU Engine'){
            $label=($name -split 'engtype_')[-1]
            $fields=@('Utilization Percentage')
        }else{$label='memory';$fields=@('Dedicated Usage','Shared Usage')}
        foreach($field in $fields){
            $key="$($models[$luid])/$label/$field"
            if(!$meters.ContainsKey($key)){$meters[$key]=@()}
            $meters[$key]+=[Diagnostics.PerformanceCounter]::new($cat,$field,$name)
        }
    }
}
try {
    $meters['frequencyMHz']=@([Diagnostics.PerformanceCounter]::new('Processor Information','Processor Frequency','_Total'))
    $meters['performancePct']=@([Diagnostics.PerformanceCounter]::new('Processor Information','% Processor Performance','_Total'))
    $meters['pagesIn']=@([Diagnostics.PerformanceCounter]::new('Memory','Pages Input/sec',''))
} catch {}
$dest=Join-Path $Folder 'engines.jsonl'
while((Get-Process -Id $GpuId -ErrorAction SilentlyContinue) -and !(Test-Path (Join-Path $Folder 'stop'))){
    $row=@{at=[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()}
    foreach($key in $meters.Keys){
        try {
            $v=foreach($m in $meters[$key]){$m.NextValue()}
            $row[$key]=($v|Measure-Object -Maximum).Maximum
        }catch{}
    }
    $row | ConvertTo-Json -Compress | Add-Content -LiteralPath $dest -Encoding utf8
    Start-Sleep -Milliseconds 1000
}
