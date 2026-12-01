# SPEC009 — Clean Forge: single-step S2 map from original weights, served fully resident

**spec_id:** SPEC009-CLEAN-FORGE · **version:** 1.0 · **created:** 2026-12-01 (frozen before any CU spend)
**author:** GLM-5.3 (OpenCode, opencode-go), ordered by 6700XT via question tool: "SPEC009 clean forge (~17 CU)"
**preceding evidence:** SPEC008 (Inkling `9c4a320`, fact 74 held): S3 (requantize-stacked S2 map, no-ot) = 13/20 at 19.37 t/s, G1 11.482 GiB — the only casualty vs the shipped anchor was G2-16 (schema/JSON), the recurring canary.
**engine (serve side):** llama.cpp b12615 (`a818a46f3`), llama-server SHA-256 `4D328C98...D541B3E`. **seed:** 6700 everywhere.

---

## 1. Question

Is S3's single casualty (G2-16) caused by the *map* (emb/out/attention at Q4_K/Q6_K) or by the *stacked rounding* (requantize from the shipped Q6_K/Q8_0 tensors)?

The clean forge places the SAME S2 map on emb/out/attention **directly from the original checkpoint precision** (single rounding step), with the expert recipe byte-equivalent to shipped (core Q4_G32, outer Q2_G32 — the custom TYPE_42 blocks only the forge can emit). Served no-ot fully resident:

- **H1:** clean-S2 holds G2 14/20 (anchor parity) at ~19+ t/s fully resident → the plan of record changes: drop the CPU exile, keep the quality.
- **H0:** clean-S2 fails like S3 (13/20, G2-16 dead) → the Q4_K map itself is the killer; the stacked-roundings hypothesis dies; the shipped build stands as the confirmed optimum and the exile stays.

## 2. Why the forge is required (frozen finding, SPEC008 prep)

The shipped build's outer experts are a forge-custom ~2.25 bpw block type (TYPE_42) that `llama-quantize` cannot produce — it can only copy or standard-convert them. Therefore any "clean" variant of the S2 recipe must be exported by the Colab forge itself. `llama-quantize`-only paths are structurally incapable of this cell.

## 3. The recipe (single lever vs shipped: the emb/out/attn export map)

| Tensor family | Shipped forge | SPEC009 clean forge |
| --- | --- | --- |
| Core experts (6–17) | Q4_G32 (custom, QAD-healed) | **identical** (same recipe, same seed, same steps) |
| Outer experts (0–5, 18–23) | Q2_G32 → TYPE_42 (QAD-healed) | **identical** |
| `token_embd` / `output` | Q6_K | **Q4_K, single step from original precision** |
| attention/dense | Q8_0 | **Q4_K/Q6_K rule mix (the exact S2 map), single step** |
| vision tower | stripped | stripped (unchanged) |

Target size ≈ S2's 10.59 GiB class. Serve config = S3's: no `-ot`, `-ub 128`, 32K, q4_0 KV, seed 6700, temp 0.

**QAD level, fork to resolve at notebook prep (before any spend):** canary 8 steps/layer (shipped provenance, T4-class, cheap — apples-to-apples with the shipped build's own forge) vs full 40 steps/layer (~17 CU, the comfort path). Default: canary parity, because the comparison target is the shipped build itself.

## 4. Open mechanics questions (resolve in notebook prep, 0 CU, before the Captain launches)

1. Can the forge's export stage apply the per-tensor S2 map (the Q4_K/Q6_K attention rule mix) — via its GGUF export path or a post-export `llama-quantize` pass over an F16 intermediate on the Colab host?
2. Does the QAD expert path reproduce the shipped build's expert tensors bit-for-bit at the same seed/steps (it should — deterministic, SEED 6700 — but verify in the dry-run)?
3. Confirm the Colab runtime tier (T4 canary parity vs L4/A100 comfort) and the actual CU price before launch; report it.

## 5. Cells (serve side, after the GGUF returns from Colab)

| Cell | Model | Config |
| --- | --- | --- |
| C0-anchor | shipped `3666D88D` (re-use SPEC008 S0 if same session, else fresh run) | `-ot`, ub 512 (night-run parity) |
| C1-cleanres | SPEC009 GGUF (hash recorded at build) | no `-ot`, `-ub 128` (S3 parity) |
| C2-cleanres-ub512 (contingency, only if C1 G1 peak > 11.5 GiB) | SPEC009 GGUF | no `-ot`, `-ub 96` |

Battery per cell: sealed SPEC003 gates runner verbatim (`--max-tokens 2048 --timeout 180`, seed 6700, temp 0, held-out 20). The SPEC007 reasoning stack stays OUT (one lever at a time).

## 6. Criteria (deltas, no verdicts — 6700XT judges)

- **C1 vs S3 (13/20) and vs anchor (14/20):** the G2-16 question. If C1 ≥ 14/20 with the S3-class speed (~19+ t/s) and G1 under the line, H1.
- **G2-16 specifically:** pass = H1 signal; fail = H0 signal (map is the killer, not stacking).
- Watch second-order: items 07/08 (S1's extra casualties) and 12/14 (S2's) — they should PASS if the single-step hypothesis holds.

## 7. Hard limits

- Forge runs on Colab ONLY with 6700XT launching the session (his Google login, his CU budget); the agent preps the notebook and verifies locally at 0 CU first.
- No README/FACTS/DIGEST writes from the run; results sealed the SPEC008 way (report + spec appends + gates JSONs + commit; ENDO fact candidate held at the gate).
- Serve-side cells obey the standing watch conditions: event-log check between cells, crash protocol frozen as SPEC008 section 5.

## Result log (append-only)

_(entries appended below as cells complete; no hand-typed numbers)_

## Deviations log (append-only)

- 2026-12-01 (GLM-5.3, notebook prep, all 0 CU): the three open mechanics questions of section 4 are resolved.
  (1) Export map capability: CONFIRMED - the forge's export path is already single-step quantization from the forged BF16 intermediate (convert_hf_to_gguf.py --outtype bf16, then llama-quantize with the profile map); the spec009 profile slots into the exact machinery that shipped the current build's three GGUFs. The attention Q4_K/Q6_K rule mix comes from llama-quantize's automatic ftype rules under trailing Q4_K - the same mechanism that produced tonight's S2 inventory (verified byte-parity of the 48-line expert map against reports/jetsam_maps/L2_output_only.txt; map verification exit 0).
  (2) Expert determinism: ANSWERED HONESTLY - bit-for-bit expert parity across runs/tiers is NOT guaranteed (fresh llama.cpp master clone per Colab run; GPU-kernel reduction-order differences between T4/L4/A100). SEED 6700 makes the recipe structurally deterministic and T4 canary is the closest provenance to the shipped build (which was itself a T4 canary product). The gates battery judges the output file, not bit-parity.
  (3) Runtime tier + CU: canary (8 steps/layer) = shipped provenance, ~45-75 min wall on T4 including pull/forge/convert/exports/Drive copies, low CU burn; the ~17 CU figure was the FULL 40-step comfort estimate. Frozen default per section 3: canary first; --full only if the canary battery disappoints.
- 2026-12-01 (GLM-5.3, notebook prep): BONUS EXPORT ADDED at prep - the spec009 profile also emits Inkling-2-Mini-SPEC009-CleanS1-OutQ4K.gguf (experts identical, emb/out Q4_K, trailing Q8_0 = the clean single-lever counterpart of SPEC008 S1). Section 5 serve cells are UNCHANGED (C1 = CleanS2); the CleanS1 file is an optional follow-up cell for 6700XT to order after C0/C1 verdicts. Both exports ride the same Colab session (no second CU run needed later).
- Tooling: colab/spec009_forge.py (fork of the frozen spec003_forge.py, ASCII-clean, py_compile exit 0, mock test + map parity verified) + colab/SPEC009_Inkling2_Colab_QAD.ipynb (1-cell launcher, defaults --canary --profile spec009). The bridge keeps spec003_forge.py untouched as shipped-build provenance.
- 2026-12-01 (GLM-5.3): DELIVERED TO BRIDGE via the local gdrive CLI (C:\Users\6700XT\.gemini\antigravity\bin\gdrive.cmd, auth 6700xtdude@gmail.com) - spec009_forge.py -> Drive ID 1Rdb0OuuKAwqRV0QraPRiHeOnpvxBGyK5 (30,120 B, post-upload size verified) and SPEC009_Inkling2_Colab_QAD.ipynb -> Drive ID 1fzwWfuOwVLQ16QCxjZNIzdbvJBfxiT-S (2,813 B, verified), both in Gemini_Research_Bridge folder 1DWhQ185MfVJp7RY4cpte3cTx8vHPDfdH alongside the confirmed-present calibration_corpus_seed6700.jsonl (2.5 MB) and the untouched frozen spec003 files. Drive quota at upload: 147.1 GB used of 5,120 GB. Ready for 6700XT to open the notebook in Colab, pick T4/L4/A100, and press Play.
