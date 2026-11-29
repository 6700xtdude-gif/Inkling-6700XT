# Per-process VRAM attribution during a 30K context fill.
# Runs against an already-live llama-server on 127.0.0.1:8080 and samples
# llama-server's own dedicated/shared alongside the adapter totals every 2 s.
param(
    [string]$Model = 'C:\models\Inkling-2-Mini-Probe-8.6GiB.gguf',
    [string]$Label = 'Attrib30K',
    [int]$TargetTokens = 30000
)

$ErrorActionPreference = 'Continue'
$repo = 'C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT'
$csv = Join-Path $repo "reports\attrib_$Label.csv"
$pidLlama = (Get-Process llama-server -ErrorAction SilentlyContinue | Select-Object -First 1).Id
if (-not $pidLlama) { throw "llama-server is not running" }
Write-Output "sampling pid=$pidLlama -> $csv"

$job = Start-Job -ScriptBlock {
    param($pidLlama, $csv)
    "t,llama_ded_gib,llama_shared_gib,adapter_ded_gib,adapter_shared_gib,other_ded_gib" | Set-Content -Path $csv
    $t0 = Get-Date
    while (((Get-Date) - $t0).TotalSeconds -lt 1500) {
        $s = Get-Date
        $procD = Get-Counter '\GPU Process Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue
        $procS = Get-Counter '\GPU Process Memory(*)\Shared Usage' -ErrorAction SilentlyContinue
        $adD = Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue
        $adS = Get-Counter '\GPU Adapter Memory(*)\Shared Usage' -ErrorAction SilentlyContinue
        $ld = (($procD.CounterSamples | Where-Object { $_.InstanceName -like "pid_${pidLlama}_*" } | Measure-Object CookedValue -Sum).Sum) / 1GB
        $ls = (($procS.CounterSamples | Where-Object { $_.InstanceName -like "pid_${pidLlama}_*" } | Measure-Object CookedValue -Sum).Sum) / 1GB
        $ad = (($adD.CounterSamples | Measure-Object CookedValue -Maximum).Maximum) / 1GB
        $as = (($adS.CounterSamples | Measure-Object CookedValue -Maximum).Maximum) / 1GB
        $row = "{0:N1},{1:N3},{2:N3},{3:N3},{4:N3},{5:N3}" -f `
            ((Get-Date) - $t0).TotalSeconds, $ld, $ls, $ad, $as, ($ad - $ld)
        Add-Content -Path $csv -Value $row
        Start-Sleep -Seconds 2
    }
} -ArgumentList $pidLlama, $csv

Start-Sleep -Seconds 3
Push-Location $repo
uv run python scripts\g1_residency_probe.py --label $Label --model $Model --target-tokens $TargetTokens --max-tokens 32 --server-cmd "already-live server; see attrib_$Label.csv" | Select-Object -Last 14
Pop-Location

Stop-Job $job -ErrorAction SilentlyContinue
Remove-Job $job -Force -ErrorAction SilentlyContinue

$rows = Import-Csv $csv
Write-Output ""
Write-Output "=== attribution summary ($Label) ==="
Write-Output ("samples: {0}" -f $rows.Count)
foreach ($k in 'llama_ded_gib','llama_shared_gib','adapter_ded_gib','adapter_shared_gib','other_ded_gib') {
    $vals = $rows | ForEach-Object { [double]$_.$k }
    $min = ($vals | Measure-Object -Minimum).Minimum
    $max = ($vals | Measure-Object -Maximum).Maximum
    $last = $vals[-1]
    Write-Output ("{0,-20} min={1:N3}  max={2:N3}  last={3:N3}" -f $k, $min, $max, $last)
}
