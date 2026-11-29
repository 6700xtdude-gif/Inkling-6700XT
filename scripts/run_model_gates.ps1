# Load one GGUF into llama-server at 32K, capture its -lv 4 ledger, run the
# SPEC-003 gate suite, then shut the server down. One model per invocation so
# only one GPU job is ever live.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_model_gates.ps1 `
#       -Model C:\models\foo.gguf -Label Jetsam-L5-30K
param(
    [Parameter(Mandatory = $true)][string]$Model,
    [Parameter(Mandatory = $true)][string]$Label,
    [int]$Ctx = 32768,
    [int]$Ub = 128,
    [string]$Kv = 'q4_0',
    [int]$Port = 8080
)

$ErrorActionPreference = 'Continue'
$repo = 'C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT'
$engine = 'C:\llama.cpp\llama-server.exe'
$ledgerLog = Join-Path $repo "reports\ledger_$Label.err.log"

if (-not (Test-Path $Model)) { throw "model not found: $Model" }

Write-Output "=== $Label ==="
Write-Output ("size : {0:N1} MiB ({1:N3} GiB)" -f ((Get-Item $Model).Length / 1MB), ((Get-Item $Model).Length / 1GB))
$sha = (Get-FileHash -Path $Model -Algorithm SHA256).Hash.ToLower()
Write-Output "sha256: $sha"

# Clean slate: never measure against a leftover server.
Get-Process llama-server -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6
if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
    throw "port $Port still open after killing llama-server"
}

$serverArgs = @(
    '-m', $Model, '-ngl', '99', '-c', $Ctx, '-np', '1', '-ub', $Ub, '-fa', '1',
    '-ctk', $Kv, '-ctv', $Kv, '--temp', '0.0', '--seed', '6700', '--jinja',
    '--host', '127.0.0.1', '--port', "$Port", '-lv', '4'
)
Write-Output "cmd  : $engine $($serverArgs -join ' ')"
Start-Process -FilePath $engine -ArgumentList $serverArgs `
    -RedirectStandardError $ledgerLog `
    -RedirectStandardOutput (Join-Path $repo "reports\ledger_$Label.out.log") `
    -WindowStyle Hidden

$deadline = (Get-Date).AddMinutes(6)
$ok = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 4
    try {
        $h = Invoke-RestMethod "http://127.0.0.1:$Port/health" -TimeoutSec 4
        if ($h.status -eq 'ok') { $ok = $true; break }
    } catch { }
}
if (-not $ok) { throw "server never became healthy; see $ledgerLog" }

Write-Output "--- ledger (buffer sizes) ---"
Select-String -Path $ledgerLog -Pattern 'model buffer size|KV buffer size|compute buffer size|rotation buffer|RS buffer|output buffer' |
    ForEach-Object { $_.Line.Trim() }
Select-String -Path $ledgerLog -Pattern 'memory breakdown|projected to use|will leave' |
    ForEach-Object { $_.Line.Trim() }

Push-Location $repo
try {
    uv run python colab\run_spec003_gates.py --base-url "http://127.0.0.1:$Port" --label $Label 2>&1 |
        Tee-Object -FilePath (Join-Path $repo "reports\gates_$Label.txt") |
        Select-Object -Last 30
} finally {
    Pop-Location
    Get-Process llama-server -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 5
    Write-Output "server stopped for $Label"
}
