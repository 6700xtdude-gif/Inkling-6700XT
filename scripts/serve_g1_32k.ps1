# SPEC-003 Gate G1 @ 32K - exact launcher for the 2026-11-29 residency run.
# Baseline is SPEC-003 section 4 verbatim; the -ot loop-pin is the repo section 3
# strategy that the sealed 8K gate run used; -lm none is the repo's documented
# requirement for 32K work (mmap stall). One lever changed vs the sealed run: -c 8192 -> 32768.
# -Kv selects the KV cache type: q8_0 is the SPEC-003 gate cell, q4_0 is the repo baseline cell.
param([string]$Kv = 'q8_0')
& 'C:\llama.cpp\llama-server.exe' `
    -m 'C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf' `
    -ngl 99 `
    -c 32768 `
    -np 1 `
    -ub 512 `
    --load-mode none `
    -fa 1 `
    --cache-type-k $Kv `
    --cache-type-v $Kv `
    -ot 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU' `
    --temp 0.0 `
    --seed 6700 `
    --jinja `
    --host 127.0.0.1 `
    --port 8080
