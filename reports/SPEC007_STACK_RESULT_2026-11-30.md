# SPEC007 Result — The Stack Moves G2: 14/20 → 15/20, With One New Crack (2026-11-30)

**Spec:** `SPEC007-G2-STACK` v1.0, frozen before GPU (commit `60842d5`)
**Order:** 6700XT via question tool: "Run SPEC007 - stacked recipe"
**Engine/model:** SHA-256 re-verified before launch — `4d328c98...` / `3666d88d...` (match sealed record)
**Server:** sealed 32K launcher + the pi-serving stack (`--reasoning-effort low --reasoning-budget 1024 --no-reasoning-preserve`); PID 3056, health OK in 10 s, absolute-path logs on disk
**Battery:** sealed SPEC003 gates runner verbatim (seed 6700, temp 0.0, max_tokens 2048, held-out 20)
**Runtime:** 23:26:30 → 23:35:54 (~9.5 min, exit 0)

## 1. Result: mixed, net +1 — first movement on G2 all night

| Item | Sealed baseline | SPEC006 nopreserve | SPEC007 stack |
| --- | --- | --- | --- |
| G2-04 (loop) | FAIL — no tool_call | FAIL (length) | **PASS — `tool_call=powershell`, finish (tool_calls)** |
| G2-19 (loop) | FAIL — missing 4096 | FAIL (length) | **PASS — all markers, finish (stop)** |
| G2-15 (loop) | FAIL — missing ```` ```diff ```` | FAIL (length) | FAIL (length) — now missing BOTH ```` ```diff ```` and `FILE_FLAG_NO_BUFFERING` |
| G2-18 (loop) | FAIL — missing 0x1002/0x73DF | FAIL (length) | FAIL (length) — unchanged |
| G2-16 (schema) | PASS | PASS | **REGRESSION — FAIL: JSON parse error at char 1** |
| G2-06/09 (wrong tool) | FAIL | FAIL | FAIL — powershell/powershell, unchanged |
| **G2 score** | **14/20** | **14/20** | **15/20 (75%)** |

G1 PASS under the stack (peak dedicated 11.271 GiB, growth +0.005 GiB). G3 17.78 t/s
vs the 35 target (same regime context as SPEC006's 17.5).

## 2. Verdict per spec: mixed — neither clean H1 nor clean H0

The mechanism is **confirmed (`observed`)**: capping thinking makes answers land.
Two of four loop failures flipped, and their finish reasons moved exactly as predicted —
G2-04 to `(tool_calls)`, G2-19 to `(stop)`. But the cap is a blunt instrument:
G2-16's schema JSON came out malformed (`Expecting property name enclosed in double
quotes: line 1 column 2`), a regression among the previously passing items, and G2-15
lost a second marker it used to produce.

Per the frozen criteria: H1 required zero regressions; H0 required no flips. This is a
genuine mixed outcome — net +1, mechanism proven, calibration unfinished.

## 3. The obvious knob for a SPEC008: budget value

1024 was the pi-serving value, not a tuned one. The failure shapes point at tuning
room: G2-15/18 still burn their whole remaining budget without landing markers, while
G2-16 may want *more* thinking to keep structured output clean. A budget sweep
(1536 / 2048) is the natural single-lever follow-up — the stack's shape stays, only the
cap moves.

## Raw artifacts

- `reports/spec003_gates_Q4G32-Q2G32-32K-stack.json` — full battery + per-item results
- `reports/serve_spec007_stack_20261130_232611.out.log` / `.err.log` — server banner
  (on disk; untracked by the repo's `*.log` gitignore convention)

~400 words | ~2 min read
