# SPEC006 — G2 Loop Failures: Does Turning Reasoning-Preserve Off Fix Them?

**spec_id:** SPEC006-G2-NOPRESERVE
**version:** 1.0 (frozen before GPU)
**created:** 2026-11-30
**author:** OpenCode agent (GLM-5.3, opencode-go), per 6700XT order "Pivot to the big lever"
**repo_root:** C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT

## Question

The sealed 32K gate run scored G2 = 14/20. Six failures: the wrong-tool pair G2-06/09
(now SPEC005-proven baked-in, not prompt-steerable) and FOUR loop/marker failures:
G2-04 (no tool_call emitted), G2-15 (missing ```diff), G2-18 (missing 0x1002/0x73DF),
G2-19 (missing 4096). SPEC003-G2-32K-MAXTOK diagnosed these as budget-insensitive
reasoning loops and named the next single-lever test: `--no-reasoning-preserve`
(build b12615 default: preserve ENABLED; `--help` text: "preserve reasoning trace in
the full history, not just the last assistant message", compatible with templates
having `supports_preserve_reasoning`).

**H1 (hypothesis):** preserve-off fixes some/all of the four loop failures without
regressing the currently passing items.
**H0:** the flag changes nothing (or offsets gains with regressions).

## Invariants (never skip)

- Engine: `C:\llama.cpp\llama-server.exe` (b12615, `a818a46f3`), SHA-256
  `4d328c9876f66f8ee3863766ac78f5794e073497c752d6cea0e3cbe54d541b3e` — re-verified
  before launch.
- Model: `C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf`, 11,925,312,288 B, SHA-256
  `3666d88d70ff8465142b3efc38e05ee7e8135bfde08b79086ec372858677f0af` — re-verified
  before launch.
- One lever ONLY: `--no-reasoning-preserve` appended to the sealed `serve_g1_32k.ps1
  -Kv q4_0` flag set. All other flags byte-identical. ABSOLUTE log paths (sealed ops
  lesson), existence verified after launch.
- Measurement battery: the sealed SPEC003 gates runner verbatim
  (`colab/run_spec003_gates.py` — G1 residency, G2 held-out 20, G3 sustained decode),
  its own baseline system prompt, seed 6700, temp 0.0.
- Comparison target: the sealed 32K gates JSON
  (`reports/spec003_gates_Q4G32-Q2G32-32K-gates-q4kv.json`, G2 = 14/20).
- Expected-unchanged: G2-06/09 (baked-in wrong-tool picks per SPEC005 v1+v2). If they
  MOVE under this server flag, that is a genuine surprise and gets recorded.
- One GPU job at a time; router down; server stopped after the run.
- Driver watch: run attended (operator at the wheel), not fire-and-forget overnight,
  per the 2026-11-30 watch conditions.

## Cell

| Cell | Scope | Config |
| --- | --- | --- |
| N1-nopreserve | full gates battery (G1+G2+G3) | sealed launcher + `--no-reasoning-preserve` |

Single cell, single lever. Per-item G2 deltas vs the sealed baseline are the result.

## Verdict criteria

- H1 supported: loop failures (G2-04/15/18/19) partially or fully flip to pass with
  zero regressions among the currently passing items.
- H0 supported: no loop items flip, or gains are offset by new failures.
- Deltas, no verdict — 6700XT judges. G1/G3 numbers recorded as context under the
  lever; the G3 metric is a different regime from tool-call decode tok/s.

## Result log (append-only)

_(entries appended below as cells complete; no hand-typed numbers)_
