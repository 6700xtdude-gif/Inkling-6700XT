# SPEC007 — G2 Loop Failures: The Pi-Serving Reasoning Stack

**spec_id:** SPEC007-G2-STACK
**version:** 1.0 (frozen before GPU)
**created:** 2026-11-30
**author:** OpenCode agent (GLM-5.3, opencode-go), per 6700XT order "Run SPEC007 - stacked recipe"
**repo_root:** C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT

## Question

The four loop failures (G2-04/15/18/19) burn the entire 2048-token generation budget
on reasoning and never land the markers or tool call (all finish at `(length)`; already
proven budget-insensitive to RAISED max_tokens by SPEC003-G2-32K-MAXTOK). The
pi-serving record validated a three-flag reasoning stack for exactly this symptom —
crisp tool turns, shorter cleaner thinking:

```
--reasoning-effort low --reasoning-budget 1024 --no-reasoning-preserve
```

(`README.md` + `reports/smoke_test_32k_q4kv.json`; pi sessions observed 16-132 char
thinking blocks under effort-low vs 473-815 chars at default.)

**H1 (hypothesis):** the stack fixes some/all of the four loop failures without
regressing the currently passing items.
**H0:** no flips, or gains offset by regressions.

## Lever definition (honest)

The recipe is the unit — three coordinated reasoning flags documented and validated
together in the pi record, tested as one cell. `--no-reasoning-preserve` alone was
already null (SPEC006: identical failure set, zero regressions). This cell does NOT
claim flag-by-flag attribution; if the stack works, follow-up isolation cells would be
needed to split effort-low from budget-1024.

**Mechanism (`hypothesis`, tested by this run):** budget 1024 caps thinking; with
`max_tokens 2048` that leaves >= 1024 tokens for content — the markers and tool calls
have room to land. Effort-low shortens the thinking block itself (pi-observed).

## Invariants (never skip)

- Engine: `C:\llama.cpp\llama-server.exe` (b12615, `a818a46f3`), SHA-256
  `4d328c9876f66f8ee3863766ac78f5794e073497c752d6cea0e3cbe54d541b3e` — re-verified
  before launch.
- Model: `C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf`, 11,925,312,288 B, SHA-256
  `3666d88d70ff8465142b3efc38e05ee7e8135bfde08b79086ec372858677f0af` — re-verified
  before launch.
- Server flags: sealed `serve_g1_32k.ps1 -Kv q4_0` set + the three-stack flags. All
  other flags byte-identical. ABSOLUTE log paths (sealed ops lesson), existence
  verified after launch.
- Measurement battery: the sealed SPEC003 gates runner verbatim
  (`colab/run_spec003_gates.py` — G1 + G2 held-out 20 + G3), baseline system prompt,
  seed 6700, temp 0.0, max_tokens 2048.
- Comparisons on disk: sealed 32K gates JSON (G2 14/20,
  `spec003_gates_Q4G32-Q2G32-32K-gates-q4kv.json`) and SPEC006 nopreserve JSON
  (G2 14/20, `spec003_gates_Q4G32-Q2G32-32K-nopreserve.json`).
- Expected-unchanged: G2-06/09 wrong-tool pair (baked-in per SPEC005 v1+v2, unmoved by
  the server flag per SPEC006). If it MOVES under the stack, that is a genuine surprise
  and gets recorded.
- One GPU job at a time; router down; server stopped after the run.
- Driver watch: attended run per the 2026-11-30 watch conditions.

## Cell

| Cell | Scope | Config |
| --- | --- | --- |
| S1-stack | full gates battery (G1+G2+G3) | sealed launcher + `--reasoning-effort low --reasoning-budget 1024 --no-reasoning-preserve` |

Single cell, one recipe lever. Per-item G2 deltas vs both comparison runs are the result.

## Verdict criteria

- H1 supported: loop failures (G2-04/15/18/19) partially or fully flip to pass with
  zero regressions among the currently passing items.
- H0 supported: no loop items flip, or gains are offset by new failures.
- Deltas, no verdict — 6700XT judges. If loop items flip, expect their finish reasons
  to move from `(length)` toward `(stop)` — that shift is part of the record.

## Result log (append-only)

_(entries appended below as cells complete; no hand-typed numbers)_
