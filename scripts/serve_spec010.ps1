# SPEC010 launcher - parameterized wrapper around the sealed SPEC008 flag set,
# extended with the DSpark speculative draft flags. Execution mechanics only;
# the frozen flags live in specs/SPEC010-CAVELING-BENCH/TEST_SPEC.md.
# Arguments are splatted to the call operator so each array element passes as
# one verbatim argument (SPEC008 S0 lesson: Start-Process array-join mangles
# the -ot regex). PRETEST-verified before any battery time is spent.
# Logs use ABSOLUTE paths (sealed lesson 2026-11-30: relative redirects silently discard).
param(
    [Parameter(Mandatory=$true)][string]$Model,
    [Parameter(Mandatory=$true)][string]$Cell,
    [int]$Ub = 128,
    [string]$Ot = 'true',
    [string]$Kv = 'q4_0',
    [string]$DraftModel = '',
    [int]$DraftNMax = 2,
    [string]$SpecType = 'draft-dspark',
    [string]$OutLog = '',
    [string]$ErrLog = ''
)
$OtEnabled = $Ot -match '^(?i:true|1|yes|on)$'
if (-not $OutLog) { $OutLog = "C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\reports\serve_spec010_${Cell}_$(Get-Date -Format 'yyyyMMdd_HHmmss').out.log" }
if (-not $ErrLog) { $ErrLog = $OutLog -replace '\.out\.log$', '.err.log' }
Write-Output "OUT_LOG=$OutLog"
Write-Output "ERR_LOG=$ErrLog"

$srvArgs = @(
    '-m', $Model,
    '-ngl', '99',
    '-c', '32768',
    '-np', '1',
    '-ub', [string]$Ub,
    '--load-mode', 'none',
    '-fa', '1',
    '--cache-type-k', $Kv,
    '--cache-type-v', $Kv,
    '--temp', '0.0',
    '--seed', '6700',
    '--jinja',
    '--host', '127.0.0.1',
    '--port', '8080'
)
if ($OtEnabled) { $srvArgs += @('-ot', 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU') }
if ($DraftModel) {
    $srvArgs += @(
        '-md', $DraftModel,
        '--spec-type', $SpecType,
        '--spec-draft-n-max', [string]$DraftNMax,
        '-ngld', '99'
    )
}
& 'C:\llama.cpp\llama-server.exe' @srvArgs > $OutLog 2> $ErrLog
Write-Output "SERVER_EXITED=$LASTEXITCODE"
