<#
.SYNOPSIS
    Launch Caveling-2-Mini with VISION (mmproj) at a chosen context size.
    Daily-driver flag set (launch_inkling.ps1) + --mmproj + $Ctx as the lever.
    Edit $Ctx and relaunch from your PowerShell IDE.
.NOTES
    - One GPU job at a time: this stops the 9931 router before launching.
      Bring it back afterwards with:  Start-ScheduledTask -TaskName 'llama-router-9931'
    - Match pi's contextWindow 1:1 with $Ctx  (~/.pi/agent/models.json).
    - Watch Task Manager > GPU > "Dedicated GPU memory": keep it under ~11.5 GiB.
      (HDMI/DWM overhead is now live on the card since the BIOS session.)
#>
param(
    [int]$Ctx = 65536,
    [string]$ModelPath = "C:\models\Caveling-2-Mini-NVFP4.gguf",
    [string]$Mmproj = "C:\models\mmproj-Caveling-2-Mini-Q8_0.gguf",
    [string]$DraftModel = "C:\models\dspark-Caveling-2-Mini-Q8_0.gguf",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8088
)

# Free the GPU: router down (restore with Start-ScheduledTask 'llama-router-9931')
Stop-ScheduledTask -TaskName 'llama-router-9931' -ErrorAction SilentlyContinue
Get-Process llama,llama-server -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$srvArgs = @(
    "-m", $ModelPath,
    "--mmproj", $Mmproj,
    "-md", $DraftModel,
    "--spec-type", "draft-dspark",
    "--spec-draft-n-max", "2",
    "-ngld", "99",
    "-ngl", "99",
    "-ot", 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU',
    "-c", [string]$Ctx,
    "-np", "1",
    "-ub", "128",
    "-lm", "none",
    "-fa", "on",
    "--cache-type-k", "q4_0",
    "--cache-type-v", "q4_0",
    "--reasoning-effort", "low",
    "--reasoning-budget", "1024",
    "--no-reasoning-preserve",
    "--jinja",
    "--temp", "1.0",
    "--top-p", "1.0",
    "--top-k", "0",
    "--min-p", "0.0",
    "--host", $BindHost,
    "--port", [string]$Port
)

Write-Host "Caveling + vision @ ${Ctx} ctx -> http://${BindHost}:${Port}" -ForegroundColor Cyan
Write-Host "  Watch Dedicated GPU memory (< ~11.5 GiB). Ctrl+C stops." -ForegroundColor Yellow
Write-Host "  Router restore: Start-ScheduledTask -TaskName 'llama-router-9931'" -ForegroundColor Yellow

& "C:\llama.cpp\llama-server.exe" @srvArgs
