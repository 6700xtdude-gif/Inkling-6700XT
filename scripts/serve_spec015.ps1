# SPEC015 launcher - parameterized wrapper around the sealed V2-5 text-only
# flag set with -c as the single lever. Execution mechanics only; the frozen
# flags and gates live in specs/SPEC015-CTX-CEILING/TEST_SPEC.md.
# Arguments are splatted to the call operator so each array element passes as
# one verbatim argument (SPEC008 S0 lesson: Start-Process array-join mangles
# the -ot regex). Logs use ABSOLUTE paths (sealed lesson 2026-11-30).
param(
    [Parameter(Mandatory=$true)][string]$Model,
    [Parameter(Mandatory=$true)][string]$Cell,
    [Parameter(Mandatory=$true)][int]$Ctx,
    [int]$Ub = 128,
    [string]$DraftModel = 'C:\models\dspark-Caveling-2-Mini-Q8_0.gguf',
    [int]$DraftNMax = 2,
    [string]$OutLog = '',
    [string]$ErrLog = ''
)
if (-not $OutLog) { $OutLog = "C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\reports\serve_spec015_${Cell}_$(Get-Date -Format 'yyyyMMdd_HHmmss').out.log" }
if (-not $ErrLog) { $ErrLog = $OutLog -replace '\.out\.log$', '.err.log' }
Write-Output "OUT_LOG=$OutLog"
Write-Output "ERR_LOG=$ErrLog"

$srvArgs = @(
    '-m', $Model,
    '-ngl', '99',
    '-c', [string]$Ctx,
    '-np', '1',
    '-ub', [string]$Ub,
    '--load-mode', 'none',
    '-fa', '1',
    '--cache-type-k', 'q4_0',
    '--cache-type-v', 'q4_0',
    '--temp', '0.0',
    '--seed', '6700',
    '--jinja',
    '-ot', 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU',
    '-md', $DraftModel,
    '--spec-type', 'draft-dspark',
    '--spec-draft-n-max', [string]$DraftNMax,
    '-ngld', '99',
    '--host', '127.0.0.1',
    '--port', '8080'
)
& 'C:\llama.cpp\llama-server.exe' @srvArgs > $OutLog 2> $ErrLog
Write-Output "SERVER_EXITED=$LASTEXITCODE"
