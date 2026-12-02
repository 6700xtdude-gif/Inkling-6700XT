<#
.SYNOPSIS
    Launch llama-server for Caveling / Inkling 2 Mini on SANDBOX (RX 6700 XT 12GB + 64GB DDR4).
    Default profile (V2-5 Quality Champion): Caveling-2-Mini-NVFP4 + DSpark n-max 2 on b12917,
    32K context, q4_0/q4_0 KV cache, -ub 128, loop-pinned -ot split (layers 6..17 in VRAM).
#>
param(
    [string]$ModelPath = "C:\models\Caveling-2-Mini-NVFP4.gguf",
    [string]$DraftModel = "C:\models\dspark-Caveling-2-Mini-Q8_0.gguf",
    [string]$SpecType = "draft-dspark",
    [int]$DraftNMax = 2,
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8088,
    [int]$Ctx = 32768,
    [string]$CacheTypeK = "q4_0",
    [string]$CacheTypeV = "q4_0",
    [int]$Parallel = 1,
    [string]$LoadMode = "none",
    [int]$Ubatch = 128,
    [int]$LogVerbosity = 3,
    [string]$ReasoningEffort = "low",
    [int]$ReasoningBudget = 1024,
    [string]$OverrideTensor = "blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU"
)

$ServerExe = "C:\llama.cpp\llama-server.exe"
if (-not (Test-Path $ServerExe)) {
    Write-Error "llama-server.exe not found at $ServerExe. Run scripts/upgrade_llama_cpp.ps1 first."
    exit 1
}
if (-not (Test-Path $ModelPath)) {
    Write-Error "Model file not found at $ModelPath."
    exit 1
}

Write-Host "Starting Caveling / Inkling 2 Mini on http://${BindHost}:$Port" -ForegroundColor Cyan
Write-Host "  Model:     $ModelPath"
Write-Host "  Draft:     $(if ($DraftModel) { "$DraftModel ($SpecType, n-max=$DraftNMax)" } else { "disabled" })"
Write-Host "  Ctx:       $Ctx | KV: ${CacheTypeK}/${CacheTypeV} | FlashAttn: on | np=$Parallel | lm=$LoadMode | ub=$Ubatch | mmproj: skipped"
Write-Host "  Reasoning: effort=$ReasoningEffort | budget=$ReasoningBudget | preserve=off"
Write-Host "  -ot:       $OverrideTensor"

$srvArgs = @(
    "-m", $ModelPath,
    "--host", $BindHost,
    "--port", [string]$Port,
    "-ngl", "99",
    "-ot", $OverrideTensor,
    "-c", [string]$Ctx,
    "-np", [string]$Parallel,
    "-lm", $LoadMode,
    "-ub", [string]$Ubatch,
    "-lv", [string]$LogVerbosity,
    "-fa", "on",
    "--cache-type-k", $CacheTypeK,
    "--cache-type-v", $CacheTypeV,
    "--reasoning-effort", $ReasoningEffort,
    "--reasoning-budget", [string]$ReasoningBudget,
    "--no-reasoning-preserve",
    "--jinja",
    "--temp", "1.0",
    "--top-p", "1.0",
    "--top-k", "0",
    "--min-p", "0.0"
)
if ($DraftModel) {
    if (-not (Test-Path $DraftModel)) {
        Write-Error "Draft model not found at $DraftModel."
        exit 1
    }
    $srvArgs += @(
        "-md", $DraftModel,
        "--spec-type", $SpecType,
        "--spec-draft-n-max", [string]$DraftNMax,
        "-ngld", "99"
    )
}

& $ServerExe @srvArgs
exit $LASTEXITCODE
