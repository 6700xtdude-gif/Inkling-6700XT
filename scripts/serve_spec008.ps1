# SPEC008 launcher - parameterized wrapper around the sealed serve_g1_32k.ps1 flag set.
# The backtick `&` call operator passes the -ot regex exactly as the sealed script does
# (the 2026-12-01 S0 abort traced to Start-Process array-join mangling that argument).
# Logs use ABSOLUTE paths (sealed lesson 2026-11-30: relative redirects silently discard).
param(
    [Parameter(Mandatory=$true)][string]$Model,
    [Parameter(Mandatory=$true)][string]$Cell,
    [int]$Ub = 512,
    [string]$Ot = 'true',
    [string]$Kv = 'q4_0',
    [string]$OutLog = '',
    [string]$ErrLog = ''
)
$OtEnabled = $Ot -match '^(?i:true|1|yes|on)$'
if (-not $OutLog) { $OutLog = "C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\reports\serve_spec008_${Cell}_$(Get-Date -Format 'yyyyMMdd_HHmmss').out.log" }
if (-not $ErrLog) { $ErrLog = $OutLog -replace '\.out\.log$', '.err.log' }

if ($OtEnabled) {
    & 'C:\llama.cpp\llama-server.exe' `
        -m $Model `
        -ngl 99 `
        -c 32768 `
        -np 1 `
        -ub $Ub `
        --load-mode none `
        -fa 1 `
        --cache-type-k $Kv `
        --cache-type-v $Kv `
        -ot 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU' `
        --temp 0.0 `
        --seed 6700 `
        --jinja `
        --host 127.0.0.1 `
        --port 8080 > $OutLog 2> $ErrLog
} else {
    & 'C:\llama.cpp\llama-server.exe' `
        -m $Model `
        -ngl 99 `
        -c 32768 `
        -np 1 `
        -ub $Ub `
        --load-mode none `
        -fa 1 `
        --cache-type-k $Kv `
        --cache-type-v $Kv `
        --temp 0.0 `
        --seed 6700 `
        --jinja `
        --host 127.0.0.1 `
        --port 8080 > $OutLog 2> $ErrLog
}
