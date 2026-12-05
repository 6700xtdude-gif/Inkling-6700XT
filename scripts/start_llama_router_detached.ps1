# start_llama_router_detached.ps1 — Tier 1 detached router launch (2026-12-03)
# Purpose: run the sealed endo router script under a parent that OUTLIVES OpenCode
# session restarts. Two OpenCode harness restarts (2026-12-02 ~23:5x and
# 2026-12-03 ~01:0x) killed the background-shell tree and took the router down
# with it; this wrapper is launched by Scheduled Task 'llama-router-9931', so
# Task Scheduler owns the process tree.
# Logs: Inkling-6700XT\logs\llama_router_detached_<yyyyMMdd>.log (append).
# Reversible: Unregister-ScheduledTask -TaskName 'llama-router-9931' + stop llama procs.

$routerScript = "C:\Users\6700XT\.gemini\antigravity\scratch\endo\SCRIPTS\start_llama_router.ps1"
$logDir = "C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir ("llama_router_detached_" + (Get-Date -Format 'yyyyMMdd') + ".log")

"=== detached router start $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File $log -Append -Encoding utf8
& powershell -NoProfile -ExecutionPolicy Bypass -File $routerScript *>&1 | Out-File $log -Append -Encoding utf8
"=== detached router exit code $LASTEXITCODE at $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File $log -Append -Encoding utf8
