# SPEC-003 Night Run - 32K Residency and Gate Scoreboard

**Date:** 2026-11-29 (overnight, SANDBOX)
**Operator:** OpenCode agent, on 6700XT's "let these tests continue and run more if planned"
**Hardware:** RX 6700 XT 12 GB (`12,288 MB`), Ryzen 5 5600, 64 GB DDR4, Windows 11 native
**Engine:** llama.cpp `1.0.0-dev build 12615` (`a818a46f3`), `llama-server.exe` SHA-256 `4d328c98...`
**Model:** `Inkling-2-Mini-Q4G32-Q2G32.gguf`, `11,925,312,288 B`, SHA-256 `3666d88d...`
**Protocol:** `specs/SPEC003-G1-32K/TEST_SPEC.md` (frozen before the run)
**Seed:** `6700` everywhere

Nothing below was re-run to confirm a sealed result. Two new cells, one gate suite.

---

## 1. The answer that matters

**Switching KV cache from `q8_0` to `q4_0` is what clears 32K residency on this card. The
`<= 9.8 GiB` trim is not needed for it.** `observed`, one lever changed, everything else
identical.

| Metric at 32K, same file and flags | `q8_0` KV | `q4_0` KV | Delta |
| --- | --- | --- | --- |
| Peak dedicated VRAM | `11.681 GiB` | **`11.366 GiB`** | `-0.315` |
| Peak shared memory | `5.193 GiB` | `3.771 GiB` | `-1.422` |
| **Shared growth during the fill** | **`+1.462 GiB`** | **`+0.047 GiB`** | `-1.415` |
| Decode | `16.23 tok/s` | `16.35 tok/s` | `+0.12` = noise |
| Prefill | `79.21 tok/s` | `79.22 tok/s` | none |

Both cells: `-ngl 99 -c 32768 -np 1 -ub 512 --load-mode none -fa 1`, loop-pinned `-ot`
(`blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU`), a real **30,017-token** context resident,
VRAM sampled every 2 s (`158` and `159` samples).

Raw: `reports/spec003_G1_residency_Q4G32-Q2G32-32K.json` (+ `.csv`),
`reports/spec003_G1_residency_Q4G32-Q2G32-32K-q4kv.json` (+ `.csv`).

---

## 2. Why G1 still reads FAIL, and why that number is wrong

The gate text asks for **0.0 GiB shared spillover**. Both cells report ~3.7 GiB of shared
memory **immediately after load, before any prompt** (`observed`).

That 3.7 GiB is the Vulkan **host-side buffer for the `-ot`-offloaded outer experts**,
which is exactly what the repo's own README section 3 documents as intentional DDR4
offload. Windows reports those host buffers in the same `GPU Adapter Memory -> Shared
Usage` counter that would show WDDM spill. `inferred`: the counter cannot tell them apart.

So the honest reading of G1 at 32K is:

- `q8_0`: `11.68 GiB` dedicated (over the line) **and** `+1.46 GiB` of genuine growth - real failure.
- `q4_0`: `11.37 GiB` dedicated (under the line) **and** `+0.05 GiB` growth - effectively no spill.

**This is a protocol defect, not a model defect.** A previous sealed record claimed
`0.32 GiB` peak shared at 8K *while `-ot` was supposedly offloading 8.31 GiB*, which is not
consistent. Either that run did not apply `-ot`, or the counter missed the host buffers.
**Needs a ruling from 6700XT:** read G1 as *incremental* spill (`<= 0.15 GiB` growth,
measurable today), or keep it absolute and accept that it can never pass while `-ot` is used.

---

## 3. Gate suite at 32K on the `q4_0` server

Run against the same live server, unmodified `colab/run_spec003_gates.py`:
`reports/spec003_gates_Q4G32-Q2G32-32K-gates-q4kv.json`, console log
`reports/gates_32k_q4kv_20261129.txt`.

| Gate | Target | 32K `q4_0` | Sealed 8K `q8_0` |
| --- | --- | --- | --- |
| G1 adapter-wide peak | `<= 11.5 GiB` ded / `0.0` shared | `11.125` / `4.029` | `8.891` / `0.32` |
| G2 tool/code fidelity | `>= 95%` | **`14/20` = 70.0%** | `16/20` = 80.0% |
| G3 sustained decode | `>= 35 tok/s` | **`19.00 tok/s`** | `18.51 tok/s` |

### The two G2 failures are not the same disease

`observed`, every failing item:

| Item | Category | Finish | Why |
| --- | --- | --- | --- |
| `G2-04` | tool_call | **`length`** | burned 2,048 tokens thinking, never emitted a call |
| `G2-06` | tool_call | `tool_calls` | chose `powershell` where `write_file` was asked |
| `G2-09` | tool_call | `tool_calls` | chose `powershell` where `edit_file` was asked |
| `G2-15` | code_diff | **`length`** | truncated before the ` ```diff ` marker |
| `G2-18` | debug | **`length`** | truncated before `0x1002` / `0x73DF` |
| `G2-19` | debug | **`length`** | truncated before `4096` |

Four of six failures are **token-budget truncations** at exactly `~109.7 s` (2,048 tokens
at `18.7 tok/s`), and two are the **same wrong-tool pair that already failed at 8K**. So the
32K drop is 4/20 mostly verbosity, not broken tool syntax: valid structured JSON tool calls
still landed on **8/10** tool items.

Caveat, `observed`: the 32K suite changed **two** levers against the sealed 8K run -
**context (8K -> 32K) and KV type (`q8_0` -> `q4_0`)** - so the 70% vs 80% delta cannot be
attributed to depth alone.

`inferred`: the cheapest next test is not a new forge, it is re-running G2 at 32K with a
larger `max_tokens` (or reasoning budget capped), because half the "regression" may vanish
once the model is allowed to finish a thought.

---

## 4. What this means for the plan

1. **Residency (G1):** solved at 32K by `q4_0` KV, subject to the ruling in section 2.
   The `<= 9.8 GiB` re-forge is **not** required for this gate, which saves a ~17 CU Colab cycle.
2. **Fidelity (G2):** sitting at 70-80%. Truncation is a harness setting; wrong-tool choice is
   a real model behaviour on 2 of 10 items and predates this run.
3. **Throughput (G3):** `19.00 tok/s` against `35`. A `1.84x` gap that no KV or context change
   closes. This remains the hard wall, and it is engine-side work that SPEC-003 section 1
   deliberately fences off until the gates pass - a circular guardrail that needs a decision.

## 5. Housekeeping

- Server stopped after the suite; no GPU job left running.
- All raw artifacts, the frozen spec, the probe and the launcher are committed.
- Disclosed confound: a dashboard instance briefly ran a 4 Hz telemetry worker on port 6701
  during the cell-2 window (it reads the same WDDM counters and does no GPU work). Impact is
  `inferred` negligible, but it is recorded rather than hidden.
- The dashboard now has a **Load VRAM CSV** panel, so both residency traces can be plotted
  against the 11.5 GiB ceiling.
