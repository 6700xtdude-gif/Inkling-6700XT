# Load-only instrumentation: what does llama.cpp actually put in VRAM vs host?
# Used to answer "why is memory moving" and "can everything stay in VRAM".
# No prompts are sent. The caller waits for /health, then kills the process.
param(
    [string]$Kv = 'q4_0',
    [int]$Ctx = 32768,
    [int]$Ub = 512,
    [string]$Model = 'C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf',
    [switch]$NoOt
)

$srvArgs = @(
    '-m', $Model,
    '-ngl', '99',
    '-c', "$Ctx",
    '-np', '1',
    '-ub', "$Ub",
    '--load-mode', 'none',
    '-fa', '1',
    '--cache-type-k', $Kv,
    '--cache-type-v', $Kv,
    '--temp', '0.0',
    '--seed', '6700',
    '--jinja',
    '-lv', '4',
    '--host', '127.0.0.1',
    '--port', '8080'
)

if (-not $NoOt) {
    $srvArgs += @('-ot', 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU')
}

& 'C:\llama.cpp\llama-server.exe' @srvArgs
