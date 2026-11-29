# SPEC-003 Min-Fit Probe — Can We Shrink It and Keep Everything in VRAM?

**Date:** 2026-11-29 · **Cost:** 0 CU (local requantization, no Colab)
**Engine:** `llama.cpp 1.0.0-dev build 12615 (a818a46f3)`, `llama-server.exe` `4d328c98...`
**Seed:** 6700 · **Context:** 32K, `q4_0`/`q4_0` KV, `-fa 1`, `--load-mode none`, `-ngl 99`, no `-ot`

---

## 1. What was built

The shipped 11.11 GiB file was requantized down with an explicit per-tensor map
(`reports/tensor_types_probe_minfit.txt`): core `gate_up` -> `q3_K`, every
`ffn_down_exps` -> `q2_0`, base `Q4_K` for attention/dense, embeddings `Q4_K`.

`observed`:
- `C:\models\Inkling-2-Mini-Probe-8.6GiB.gguf`, **8.625 GiB** (`9,260,666,016 B`),
  SHA-256 `96caebcdb4ca00154a49bfc5218e0135e284ca544b06c431935c2636d2c33ab5`
- Predicted size matched exactly: `8,820.24 MiB` dry-run vs `8,625` GiB on disk.
- Quantize wall time: `38.6 s`. Log: `reports/requant_probe_20261129.txt`.

## 2. Memory: the hypothesis was right

`-lv 4` ledger at load (`reports/load_breakdown_probe86_ub128.err.log`):

| Buffer | MiB |
| --- | --- |
| Vulkan0 model | 8,571.78 |
| Vulkan_Host model | 248.46 |
| Vulkan0 KV (32K + SWA) | 344.25 |
| Vulkan0 compute (`ub 128`) | 856.99 |
| **Total asked of VRAM** | **10,021 MiB = 9.79 GiB** |

`observed` at a fully-resident 30,017-token context:

| Metric | Value |
| --- | --- |
| Idle dedicated | `11.641 GiB` |
| **Peak** dedicated | **`11.641 GiB`** |
| Idle shared | `4.485 GiB` |
| **Peak** shared | **`4.485 GiB`** |
| Shared growth during fill | **`0.000 GiB`** |

Idle and peak are identical to three decimals across 172 samples. **Nothing moved.**
Compare with the shipped file: `+0.047 GiB` growth at `q4_0` KV and `+1.462 GiB` at `q8_0`.

The 4.485 GiB of shared is the RDP desktop baseline (4.155 GiB measured with no model
loaded), not model spill. The model itself owns 248 MiB of host buffers.

## 3. Speed: faster decode, slower prefill

| Run | Decode | Prefill | Notes |
| --- | --- | --- | --- |
| Shipped 11.11 GiB + `-ot`, ub 512, 30K | `16.35 t/s` | `79.21 t/s` | 2 GiB of experts on CPU |
| Probe 8.6 GiB, no `-ot`, ub 128, 4K | `20.02 t/s` | `108.84 t/s` | |
| Probe 8.6 GiB, no `-ot`, ub 128, **30K** | **`18.54 t/s`** | `63.60 t/s` | zero spill |
| Probe, G2 suite (`max_tokens=2048`) | `21.41 t/s` | - | short/garbled answers |

`observed`: decode improves `+13%` at 30K with no host traffic. Prefill pays for `ub 128`
(`63.6` vs `79.2`), because the smaller compute batch is the price of staying resident.

## 4. Quality: this is where it dies

`reports/spec003_gates_Probe86-MinFit-32K-gates.json`, unmodified gate harness:

| Gate | Result |
| --- | --- |
| G2 tool/code | **`3/20` = 15.0%** |
| G3 decode | `21.41 t/s` |

`observed` failure shape: `finish_reason` histogram is `length=13, tool_calls=3, stop=4`.
Thirteen responses rambled to the 2,048-token cap at ~96-99 s; most tool prompts produced
no structured call at all; one printed raw JSON as text. That is degeneration, not the
truncation pattern seen at 8K/32K on the healthy file.

**Conclusion `observed`: 2-bit on the 3x looped core is unusable.** Note this was a naive
requant with no QAD healing, so it is the worst case — but a 3x-compounded 2-bit error on
the layers that execute three times per token is not a promising place to spend CU.

## 5. The map that actually makes sense

Keeping the looped core's `down` projection at `q4_0` and only trimming `gate_up` to
`q3_K`, with `Q4_K` embeddings, dry-runs at **`9,799.86 MiB` = 9.57 GiB (3.15 BPW)**, no
fallbacks (`reports/tensor_types_trim_qcore.txt`).

Budget at `ub 128`, 32K, `q4_0` KV, no `-ot`:

| Session | Model | + KV/compute | + desktop | Total vs `12,288 MiB` |
| --- | --- | --- | --- | --- |
| Console/headless | 9,800 | 1,201 | ~1,000 | `12,001` - fits by ~290 MiB |
| RDP active | 9,800 | 1,201 | ~2,022 | `13,023` - over by ~735 MiB |

So the trim variant needs **console/headless** to be fully resident, or a deeper `-ub`
reduction, or a 16K context. Under an active RDP desktop it will not fit.

## 6. Recommendation

1. **Forge the `trim` profile on Colab** (core `gate_up` `q3_K`, core `down` `q4_0`, outer
   `q2_0`, embeddings `Q4_K`) with `--full` 40 steps/layer. ~9.57 GiB, ~17 CU.
   This is the smallest map with a defensible quality floor, because it never touches the
   tensor family that collapsed tool calling.
2. **Do not spend CU on the 8.6 GiB min-fit.** The free probe already showed what it does.
3. Expect: all-resident at 32K, decode around `19 t/s` at depth (vs `16.35` today), prefill
   around `64 t/s` at `ub 128`. Gate G3 (35 t/s) stays out of reach; that is engine work,
   not model size.
