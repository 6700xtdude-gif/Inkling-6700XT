# One-shot VRAM sample, attributing memory to the llama-server process itself.
#
# Why this exists: '\GPU Adapter Memory(*)\Shared Usage' with a max-across-adapters
# aggregation returned a single constant value for 172 samples across a 30K prefill
# (see reports/PROBE86_RESULTS_2026-11-29.md and the correction note in
# reports/MEMORY_LEDGER_2026-11-29.md). This box exposes two Vulkan adapters (RX 6700 XT
# plus a Microsoft Remote Display Adapter under RDP), so the adapter-level counter is not
# a trustworthy measure of what llama.cpp is doing. '\GPU Process Memory(pid_<PID>_*)'
# names the owner and changes when the owner's usage changes.
#
# Output: one JSON object on stdout.
#   proc_ded_gib    sum of this process's dedicated (VRAM) allocations across adapters
#   proc_shared_gib sum of this process's shared (system RAM) allocations across adapters
#   adapter_ded_gib   max across adapters, kept only for comparison with older runs
#   adapter_shared_gib max across adapters, same caveat
#
# Exit codes: 0 always when a sample was produced; 2 when no matching process is running.

param(
    [string]$ProcName = 'llama-server',
    [string]$Match = 'llama*'
)

$ErrorActionPreference = 'Continue'
$GB = 1073741824.0

$proc = Get-Process -Name $ProcName -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) {
    $proc = Get-Process -Name $Match -ErrorAction SilentlyContinue | Select-Object -First 1
}
if (-not $proc) {
    Write-Output '{"pid":null,"proc_ded_gib":null,"proc_shared_gib":null,"adapter_ded_gib":null,"adapter_shared_gib":null}'
    exit 2
}

$pidTag = $proc.Id

function Get-Sum {
    param([string]$Path)
    try {
        $c = (Get-Counter -Counter $Path -ErrorAction Stop).CounterSamples
        if (-not $c) { return $null }
        $sum = ($c | Measure-Object -Property CookedValue -Sum).Sum
        if ($null -eq $sum) { return $null }
        return [math]::Round($sum / $GB, 3)
    } catch {
        return $null
    }
}

function Get-Max {
    param([string]$Path)
    try {
        $c = (Get-Counter -Counter $Path -ErrorAction Stop).CounterSamples
        if (-not $c) { return $null }
        $max = ($c | Measure-Object -Property CookedValue -Maximum).Maximum
        if ($null -eq $max) { return $null }
        return [math]::Round($max / $GB, 3)
    } catch {
        return $null
    }
}

$procDed = Get-Sum "\GPU Process Memory(pid_${pidTag}_*)\Dedicated Usage"
$procShr = Get-Sum "\GPU Process Memory(pid_${pidTag}_*)\Shared Usage"
$adDed = Get-Max '\GPU Adapter Memory(*)\Dedicated Usage'
$adShr = Get-Max '\GPU Adapter Memory(*)\Shared Usage'

$out = [ordered]@{
    pid               = $pidTag
    proc_ded_gib      = $procDed
    proc_shared_gib   = $procShr
    adapter_ded_gib   = $adDed
    adapter_shared_gib = $adShr
}

Write-Output ($out | ConvertTo-Json -Compress)
exit 0
