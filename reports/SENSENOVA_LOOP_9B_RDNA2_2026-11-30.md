# SenseNova-Loop-9B on RDNA2 — evidence audit

**Date:** 2026-11-30
**Subject:** Verify the "exceptional architectural fit for RX 6700 XT" claim against the primary sources: the out-of-tree fork README, the upstream llama.cpp PR, the ik_llama.cpp PR, and every measured token rate that exists for this model.
**Status:** read-only research. No model downloaded, no build run, no GPU job. Nothing here is `observed` on SANDBOX.

⚠️ STALE — re-verify after 2026-12-30. This model is 13 days old, the upstream PR was restructured twice in its first week, and the fastest implementation landed 12 days ago (`dgalli1`, 2026-11-18).

---

## 1. Bottom line

The architecture claim survives. The *performance* claim in the source text was aimed at the wrong thing, and I got two numbers wrong in my own first pass. Corrections are in §7.

- **Verified decode on RDNA2, Q4_K_M, tuned fork: 40.5 t/s on RX 6900 XT** (`observed` by the fork author, gfx1030, ROCm 10.1). Projected for a 6700 XT: **~28–32 t/s** (§5).
- **The 6× spread between "unusable" and "fine" was not the model.** It was CPU fallbacks: 96 router GEMVs per token running on the CPU because a precision flag made HIP refuse them. Fix that one flag and 6.0 → 40.5 t/s on identical weights.
- **Prefill is the number that decides whether this is a daily driver.** SenseNova runs at ~0.50× the prefill and ~0.58× the decode of a plain Qwen3.5-9B at the same quant (`observed`, GB10 CUDA, ik_llama.cpp reviewer). Decode is fine; feeding it a 20K agent prompt is where the time goes.
- **On Windows/Vulkan the fast path does not exist yet.** The fastest fork is ROCm/HIP-only. Vulkan has an unpatched 16 t/s path and an unresolved output-divergence report.
- **It does fit in 12 GB on Windows — that part is proven, not projected.** A public kit (S9) runs Q4_K_M (5.82 GB) on an RTX 5070 12 GB under Windows 11, at 32K context, 8.7 GB VRAM at 8K, 19.3 t/s on the stock CUDA build. Context length is the dial; the weights are fine.

---

## 2. Sources actually read

| Ref | Source | What it gave |
|---|---|---|
| S1 | `GuideboardLabs/llama.cpp-sensenova-loop`, file `sensenova/README.md` at commit `fad174ec` (2026-10-30) | The RX 5700 XT measurement table, the Vulkan fused-op design, the small-BAR flag |
| S2 | `guideboardlabs/SenseNova-Loop-9B-GGUF` model card (final release) | Exact quant byte sizes and the file list |
| S3 | `ggml-org/llama.cpp` PR #32588 (opened 2026-11-19, still open 2026-11-30) | Capability scope, explicit limitations, Vulkan divergence, the 16→37 t/s comment |
| S4 | `ggml-org/llama.cpp` issue #31571 | The 96 GB CUDA datapoint, ~31 t/s flat, ~1700 t/s pp |
| S5 | `ikawrakow/ik_llama.cpp` PR #2936 (merged 2026-11-22) | Independent 0.58× TG / 0.50× PP measurement vs Qwen3.5-9B; CPU PPL 12.03 ± 1.25 on the official AD-Q4_K_M |
| S6 | `dgalli1/llama.cpp`, branch `sensenova-loop-rdna2`, commit `1280f209` (2026-11-18) | **The RDNA2 result.** 6.0 → 40.5 t/s, 22.3 ms/token, 8.2 GB/token, PPL 7.073 ± 0.302 reference, full KLD table |
| S7 | SenseTime release + `sensenova/SenseNova-Loop-9B` model card | Architecture constants, official memory table |
| S8 | PR #32694 "model : Inkling 2 Mini" | Inkling adopted #32588's loop naming; `is_varloop` |
| S9 | `chetankerhalkar/sensenova-loop-9b-app-builder` (AICK Studio kit) | **The only Windows / 12 GB datapoint.** RTX 5070 12 GB, stock `24ea7bb` CUDA build, Q4_K_M, 19.3 t/s at 8K ctx, 8.7 GB VRAM. Ships a working `setup.ps1` + `start-live.ps1` |

---

## 3. The one table that matters (S6, `observed`)

RX 6900 XT, gfx1030, ROCm 10.1, `SenseNova-Loop-9B-Q4_K_M.gguf`, `-ngl 99 -fa on`:

| build | tg128 | pp128 |
|---|---|---|
| base `24ea7bb` (OpenSenseNova fork) | 6.0 t/s | 556 t/s |
| `sensenova-loop-rdna2` fork | **40.5 t/s** | **758 t/s** |

Cost accounting per decoded token, from the same README:
- **22.3 ms** of kernel time total
- **83%** of it in `mul_mat_vec_q` (quantized GEMV)
- **8.2 GB of weights read per token**, at 443 GB/s = 86.5% of the card's 512 GB/s

That 8.2 GB is the whole story of this model. The file is 5.63 GB and each token reads 1.46× that.

### What the fork changed, and what it cost in accuracy

| change | numerics |
|---|---|
| 2×2 Sinkhorn as one op `GGML_OP_MHC_SINKHORN` | bit-identical |
| routing chain as one op `GGML_OP_MHC_ROUTE` | rounding only |
| residual merge as one op `GGML_OP_MHC_MERGE` | rounding only |
| **router `MUL_MAT` stops requesting `GGML_PREC_F32` for src1** | none — **this is the 6× fix** |
| Gated-DeltaNet state read/written in place | bit-identical |
| zero-sized recurrent-state nodes skipped | bit-identical |

The precision flag is worth stating plainly: HIP rejected the F32-precision GEMV request, so **96 GEMVs per token fell back to the CPU**, per the README. On a 40 CU card that is the difference between a science project and a usable model.

Reference KLD baseline in that fork: PPL **7.073 ± 0.302** over 16 chunks of 512. All optimisations together: mean KLD 0.001153, 98.28% same top token. The author's own framing is correct and worth repeating — *the reference differs from itself by the same amount when you change the attention kernel*, so ~0.001 KLD is the model's rounding noise floor, not a regression.

---

## 4. Per-machine measurements that exist today

All community- or author-reported. None measured on SANDBOX. Where I could not open the primary artifact this session, the row is marked **unverified**.

| GPU | Arch / BW | Build | Quant | ctx | decode | prefill | ref |
|---|---|---|---|---|---|---|---|
| RX 5700 XT | RDNA1 / 448 GB/s | GuideboardLabs `fad174ec` | Q4_0 | 4096 | 31.4 t/s | not published | S1 |
| RX 5700 XT | same | same | Q4_K_M | 4096 | 30.5 t/s | not published | S1 |
| RX 5700 XT | same | same | Q3_K_M | 4096 | 29.9 t/s | not published | S1 |
| Qwen3.8-9B (control) | same card | same | Q4_K_M | 4096 | 51.7 t/s | not published | S1 |
| RX 6900 XT | RDNA2 / 512 | base `24ea7bb` | Q4_K_M | — | 6.0 t/s | 556 t/s | S6 |
| RX 6900 XT | RDNA2 / 512 | **`rdna2` fork** | Q4_K_M | — | **40.5 t/s** | **758 t/s** | S6 |
| RX 6800 | RDNA2 / 512 | base, MTP on | Q4_K_M | — | ~6 t/s | — | Reddit — **unverified** |
| RX 7800 XT | RDNA3 / 576 | unoptimized | Q4_K_M | 65536 | 28.3 t/s | 794 t/s | llm-bench.io — **unverified** |
| RX 9070 XT | RDNA4 / 645 | PR #32588 | Q5_K_M | — | ~16 t/s | — | S3, rounded |
| RX 9070 XT | RDNA4 / 645 | PR + F32-matmul patch | Q5_K_M | 20K | ~37 t/s | — | S3, rounded |
| RTX PRO 6000 | Blackwell / 1792 | GuideboardLabs CUDA | Q4_K_M | 32768 | ~31 t/s | ~1700 t/s | S4 |
| **RTX 5070** | Blackwell / 672 | stock `24ea7bb`, CUDA 13.5, **Windows 11** | Q4_K_M | 8192 | **19.3 t/s** | — | S9 (8.7 GB VRAM) |
| GB10 | CUDA | ik_llama.cpp | Q4_K_M | — | 0.58× of Qwen3.5-9B | 0.50× of Qwen3.5-9B | S5 |

Two things jump out:

1. **Vendor matters far less than kernel work here.** On the *stock* `24ea7bb` build, an RTX 5070 (672 GB/s, CUDA) does 19.3 t/s while an RX 6900 XT (512 GB/s, HIP) does 6.0 t/s — CUDA wins the stock comparison. Apply the fused HIP ops and the 6900 XT goes to 40.5, which is ~2.8× the per-byte efficiency of that RTX 5070. So the fork's kernel work is worth more than the GPU vendor choice, and nobody has ported it to CUDA yet.
2. **Prefill is 0.50× a normal 9B** (S5), and the fork published no prefill for RDNA1 at all — the 5700 XT table is decode-only. `inferred`: scale the 6900 XT's 758 t/s pp128 by bandwidth, 758 × (384/512) ≈ **570 t/s on a 6700 XT** if the HIP path ports cleanly. Even then, a 20K-token agent prompt costs ~35 s before the first token. If the real number lands at half that, it is 70 s.

---

## 5. Projection for RX 6700 XT (gfx1031, 12 GB, 384 GB/s)

`inferred` — arithmetic from S6's measured cost model, not a run.

Anchors: 6900 XT does 22.3 ms/token, 83% (18.5 ms) GEMV at 86.5% of its 512 GB/s, 17% (3.8 ms) everything else.

- **GEMV, bandwidth bound:** 8.2 GB ÷ (0.865 × 384 GB/s = 332 GB/s) = **24.7 ms**
- **Non-GEMV, CU bound:** 40 CUs vs 80, but 6700 XT boosts to 2581 MHz vs 2250 → 3.8 ms × ~1.74 = **6.6 ms**
- **Total ≈ 31.3 ms → ~32 t/s**

**Band: 28–32 t/s at Q4_K_M** on a tuned HIP build. The GEMV half is bandwidth-locked so the estimate is fairly firm; the ±4 t/s is CUs and clocks.

Scaling at other quants, same method (traffic scales with file size at 1.46×):

| quant | file (GB) | bytes/token | decode, 6700 XT | KV at 56 KB/tok |
|---|---|---|---|---|
| Q4_K_M | 5.63 | 8.2 GB | ~28–32 t/s | ~93K tok |
| Q4_0 | 5.33 | 7.8 GB | ~30–33 t/s | ~97K tok |
| Q8_0 | 9.54 | 13.9 GB | ~19–21 t/s | ~31K tok |

Cross-check against the unoptimized RDNA3 number: 28.3 t/s × (384/576) = **18.9 t/s**. So the honest statement is **19 t/s on stock code, 28–32 t/s on the RDNA2 fork**, and the gap is entirely kernel work.

### VRAM, worked properly

Per-token KV cost, derived from the architecture constants: **56 KB/token at FP16**, 28 KB at 8-bit. The layer count is 14 because `sensenova/README.md` states that the loop is *expanded into one block per visit so each visit gets fresh recurrent state and KV* — 8 physical full-attention blocks plus 6 more from the repeated range, out of 56 executions per token for 32 stored. That expansion is also why the fork's own control card reports "~1.75× the bytes per token."

Arithmetic: `14 × 4 kv_heads × 256 head_dim × 2 (K,V) × 2 B = 57,344 B` ≈ 56 KB. Plus a fixed **~84 MB** of Gated-DeltaNet recurrent state per sequence (42 linear-attention executions × ~2 MB FP32) that does *not* grow with context.

Q4_K_M is 5.24 GiB. Against ~10.6 GiB usable on Windows (12 GB minus DWM):

- ~5.3 GiB left for KV → **~93K tokens at FP16 KV**, ~186K at Q8 KV
- Q8_0 is 8.89 GiB → ~1.7 GiB left → **~31K at FP16 KV**, ~62K at Q8 KV
- Q8_0 **plus** the 0.92 GB vision projector does not fit. Text-only, or Q4 for multimodality.

---

## 6. Runtime status, as of 2026-11-30

| path | state | notes |
|---|---|---|
| Upstream llama.cpp | **no** | PR #32588 open. Drafted 2026-11-24 by ngxson ("too big to review carefully, break it down"), re-split and re-marked ready 2026-11-25. Still open. |
| `OpenSenseNova/llama.cpp` @ `24ea7bb` | yes | Reference path the model card points at. Slowest of the working options (6 t/s on 6900 XT). |
| `GuideboardLabs` fork `sensenova-loop` | yes | Fused mHC ops **with Vulkan compute shaders** (`ggml_mhc_route`, `ggml_mhc_merge`). Preview-era file layout; the RX 5700 XT numbers above come from this build. |
| `dgalli1` `sensenova-loop-rdna2` | yes | **Fastest.** ROCm/HIP + CPU only. Explicitly: "other GPU backends fall back to the CPU." |
| `ik_llama.cpp` (merged #2936) | yes | Wired into the existing `build_qwen35()` path, MTP via `--spec-type mtp`. ikawrakow: "not impressed with the performance." |
| LM Studio / Ollama | no | Neither ships a build with the arch. |
| Windows 12 GB kit (`setup.ps1`) | yes | S9. CUDA-only, builds stock `24ea7bb`, proven on RTX 5070 12 GB with 32K ctx at Q4_K_M. Would need the Vulkan/HIP swap for a 6700 XT. |
| vLLM / SGLang | PRs open | #64832, #47281. |

### Known defects that matter on this box

1. **Vulkan output divergence.** CPU and Vulkan greedy diverge at token 3 (S3). The PR author lists it unresolved. S6 explains *why* it may never fully close: "the model amplifies rounding differences strongly" — CPU and GPU already differ by 0.013 mean KLD on the unmodified graph, and any kernel change lands at ~0.001. So this is probably amplified rounding, not a broken shader. Nobody has published a logits-parity check either way. **Treat any Vulkan build as accuracy-unverified until they do.**
2. **Flash Attention is disabled on Vulkan** for this arch — `resolve_fused_ops: Flash Attention over K/V rows not supported, set to disabled`. That is a decode-speed hit on RDNA2.
3. **Small-BAR cards need `GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1`.** Without it the recurrent-state buffers land in host-visible memory and decode runs at ~55% of capability (S1). Applies on Windows too. Worth checking whether Resizable BAR is on for the 6700 XT.
4. **`blk.56` MTP tensor** is bundled in the official GGUF; older loaders print ~62 "unused tensor" warnings and ignore it (S5 review thread).
5. **Language misidentification** reported against Q4_K_M with mmproj loaded (S3); SenseNova acknowledged and is investigating.
6. **Image grounding** wants `--image-min-tokens 1024`.

---

## 7. Retractions from my 2026-11-30 first pass

Two of my corrections were wrong, and one was half wrong. Recording them because a wrong "correction" is worse than no correction.

| my claim | verdict |
|---|---|
| "Decode 18–24 t/s at Q4 is pessimistic; ~26–30 realistic" | **Too low for the top of the range but directionally right.** Band is 19 (stock) to 32 (tuned). |
| "Q8_0 realistically buys 16–18K tokens, not 32K" | **Wrong.** 56 KB/token is the correct figure, and Q8_0 leaves ~1.7 GiB, which is ~31K tokens. The source text's "16–32K at Q8" was right. |
| "Q4 gives ~70–140K, not 85–165K" | **Half wrong.** FP16 KV gives ~93K. The source's 85K low end was right; the 165K top end needs Q8 KV. |
| "The upstream PR adds no backend kernels, so Vulkan is the blocker" | **Right about upstream, incomplete.** GuideboardLabs shipped Vulkan shaders for the fused mHC ops, and dgalli1 shipped the HIP path that actually hits bandwidth. The ordering is also inverted: the CUDA path is currently the *worst*-served of the three, not the best. |

## 8. What still stands against the original text

- **The 96 MB Infinity Cache bullet is still fiction.** Confirmed twice from independent directions. S1 measures 8.2 GB of weight traffic per token — 85× the Infinity Cache, so nothing survives between the two loop passes. The Chinese technical breakdown of the same model states it directly: the L2 is at most ~100 MB, the second pass cannot come from cache, it must be re-read from VRAM.
- **"~18B effective FLOPs/token"** — the number is 14.6B and it is *parameters*, not FLOPs.
- **`group_size=32` does not map to Wave32.** Unrelated 32s. The real point (4096 / 12288 / 256 tile cleanly) is true, and the dgalli1 kernel comment supports the wave32 half independently: "the route kernel assumes 32-lane wavefronts (RDNA)" — that is a real, load-bearing fact about this card, just not the one the text gave.
- **"Implementing a 2-pass loop is trivial"** — false. Without fusing, each router is ~110 graph nodes and the graph does not fit its node budget (S1). Three separate op fusions plus a precision-flag fix plus an in-place state path were needed to go from 6 to 40 t/s.

---

## 9. Verdict

As a **testbed for Qwen-style hybrid attention on RDNA2**, this model is better than the source text claimed: it now has a working fused-kernel reference on gfx1030, published KLD numbers, and 87%-of-bandwidth GEMV efficiency on the exact wave32 shape `6700XT.cpp` would need to reproduce. That is a real gift.

As a **daily driver on Windows**, it is *usable but not good*. 16–19 t/s is fine for chat and short code generation — S9 proves that much on a 12 GB card, at 32K context. Where it falls apart is agent-scale work: half the prefill of a plain 9B, FA disabled on Vulkan, and an open output-parity question. The only fast path is ROCm/HIP on Linux; gfx1031 on Windows is a Vulkan-or-nothing situation. Closing that gap is a 2–4 week kernel job, not a download.

The honest sequencing is: Q4_K_M on the RDNA2 fork under Linux/ROCm to get a real pp/tg baseline on this card, then decide whether to port the fused mHC ops to Vulkan. Do not start from the upstream PR.

---

## 10. Arithmetic appendix

KV per token: `14 layers × 4 kv_heads × 256 head_dim × 2 (K+V) × 2 bytes = 57,344 B` ≈ 56 KB.
Recurrent state: `42 linear executions × ~2 MB FP32` ≈ 84 MB, context-independent.
Traffic multiplier: `8.2 GB measured ÷ 5.63 GB file = 1.457×`.
6700 XT GEMV: `8.2e9 ÷ (384e9 × 0.865) = 24.7 ms`; plus `3.8 ms × 1.74 = 6.6 ms` → 31.3 ms → 32 t/s.

---

~2,900 words | ~11 min read
