# SPEC006 Result — Reasoning-Preserve Off: No Effect on the Loop Failures (2026-11-30)

**Spec:** `SPEC006-G2-NOPRESERVE` v1.0, frozen before GPU (commit `4596895`)
**Order:** 6700XT via question tool: "Pivot to the big lever"
**Engine/model:** SHA-256 re-verified before launch — `4d328c98...` / `3666d88d...` (match sealed record)
**Server:** sealed 32K launcher + ONE flag: `--no-reasoning-preserve` (PID 13072; banner confirmed the template `supports_preserve_reasoning`, so the lever was live, not a no-op; absolute-path logs on disk)
**Battery:** sealed SPEC003 gates runner verbatim (seed 6700, temp 0.0, max_tokens 2048, held-out 20)
**Runtime:** 23:06:30 → 23:22:21 (~16 min, exit 0)

## 1. Result: H0 supported — G2 stays 14/20, identical failure set

| Gate | Sealed 32K baseline | N1-nopreserve | Delta |
| --- | --- | --- | --- |
| G1 residency | PASS (peak 11.366 GiB) | PASS (peak dedicated 11.271 GiB, growth +0.005 GiB) | no concern; both under the 11.5 limit |
| G2 fidelity | 14/20 | **14/20** | **zero fixes, zero regressions** |
| G3 sustained decode | ~19 t/s (target 35) | **17.5 t/s** (target 35) | both fail the 35 target; single-run delta, variance uncharacterized |

The six failures are the same six (`observed`): G2-04 (no tool_call), G2-06/09 (wrong
tool), G2-15/18/19 (missing markers). All four loop failures finish at `(length)` —
the 2048-token budget exhausts before the markers land — matching the
budget-insensitive loop diagnosis from SPEC003-G2-32K-MAXTOK. Turning preserve off
changes none of it.

## 2. What this rules out, and what's left

- **Ruled out (`observed`, one lever):** reasoning-preserve is NOT the loop failures'
  cause. The server-side flag is exonerated alongside the two SPEC005 prompt levers.
- **Wrong-tool pair:** unmoved here too (powershell/powershell) — so the server flag is
  not the steering surface either; G2-09's `read_file` move under SPEC005 C1/C2 was
  prompt-lever-specific.
- **Remaining fork (the pi-serving recipe, `README.md` + `smoke_test_32k_q4kv.json`):**
  stack `--reasoning-effort low --reasoning-budget 1024` (the config validated in pi
  smoke tests that keeps tool turns crisp). That is a two-lever cell by design — the
  recipe is the unit — for a future SPEC007 if 6700XT orders it.

## Raw artifacts

- `reports/spec003_gates_Q4G32-Q2G32-32K-nopreserve.json` — full battery + per-item results
- `reports/serve_spec006_nopreserve_20261130_230612.out.log` / `.err.log` — server banner
  (on disk; untracked by the repo's `*.log` gitignore convention)

~340 words | ~1.5 min read
