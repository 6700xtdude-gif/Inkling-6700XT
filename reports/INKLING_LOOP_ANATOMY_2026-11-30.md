# Inkling 2 Mini — What the Loop Actually Is

**Date:** 2026-11-30
**Scope:** architecture of the merged `inkling2_loop` implementation, read from source and from the local `UD-Q4_K_XL` GGUF. No runs, no downloads, no config changes.
**Base evidence:** PR [#32694](https://github.com/ggml-org/llama.cpp/pull/32694), merged 2026-11-20 (`29b52d3`), the `thinkingmachines/Inkling-2-Mini` `config.json`, and the already-verified local file `C:\models\Inkling-2-Mini-UD-Q4_K_XL.gguf` (`reports/tensor_layout.json`, `744` tensors).

---

## 1. The one-paragraph answer

The loop is **not** "run the middle 12 layers three times." It is **three passes where passes 2 and 3 read the previous pass's work through a learned cross-pass attention**, and mix that reading back into the Q, K, V and FFN inputs of every core layer through a rank-64 gate. The three passes are therefore not interchangeable copies — pass 2 can see what pass 1 produced, pass 3 can see pass 2. That is the whole reason the trick buys depth without buying weights, and it is also why the passes cannot be run in parallel or reordered.

`observed` — `src/models/inkling2-loop.cpp` at `29b52d3`, graph body:

```
for (uint32_t pass = 0; pass < m.n_passes; ++pass) {
    bank.assign(blocks.begin() + prelude_blocks.size() + 1, blocks.end());
    bank_out = cur;
    cur = prelude;                       // every pass restarts from the prelude output
    for (int ip = start; ip < end; ++ip) {
        cur = build_layer(il, ip, cur, blocks,
                          mix(bank, bank_out, loop.msg_query), &loop);
    }
}
```

The `mix()` primitive is one attention head over a tiny bank of residual states, with a learned query (`src/models/inkling2.cpp:178`):

```
states  = rms_norm(concat(pass_bank..., cur))        // ~13 states, one per block
scores  = softmax(states · msg_query / sqrt(2304))
message = statesᵀ · scores
```

So each core layer owns **four learned query vectors** (`loop_msg_query` is `[2304, 4]` — packed in `q, kv, kv, q` order by the converter), one each for Q, K, V and the MLP. The message is then gate-mixed into the layer input:

```
gate   = down( concat(rms_norm(cur), rms_norm(message)) )   // 4608 → 64
gain   = tanh(gain_proj(gate))                              // 64 → 2304
forget = tanh(forget_proj(gate))                            // 64 → 2304
out    = cur − forget·cur + gain·message
```

That is `(1 − forget)·cur + gain·message`. Because `gain` is a `tanh` it can go negative and `1 − forget` can reach 2, so this is a **gated additive message, not an average** — the model can amplify a pass, not just blend it.

---

## 2. The numbers that fall out

| Quantity | Value | Source |
| --- | --- | --- |
| Physical layers | 24 | `config.json`, `block_count` |
| Loop core | layers `6..17` (12 layers, aligned to the 6-layer attention-residual block) | `loop.start=6`, `loop.end=18` |
| Passes | 3, fixed | `loop.count=3`, `loop.varying=false` |
| Logical execution | `6 + 3×12 + 6 = 48` | `layer_phys()` |
| Cache slots | `24 + 2×12 = 48` | `n_slot = n_phys + (n_passes−1)·(end−start)` |
| Weights stored | **once** — `layers[il] = layers[layer_phys(il)]` | `load_arch_tensors()` |
| Per-slot state | own KV **and** own short-conv recurrent state | `filter_attn`/`filter_recr = true` |
| Controller rank | 64 | `loop.gate_rank` |
| Loop tensors | 156 of 744 (13 patterns × 12 layers), all **F32** | local `tensor_layout.json` |
| F32 loop payload | `113,688,576 B` = **108.4 MiB**, unquantizable | local tensor inventory |

The `F32` part matters: `tensor_force_quant()` returns `F32` for `loop_msg_query`, `_ctrl_down`, `_ctrl_gain`, `_ctrl_forget`, and `llama-quant.cpp` refuses to quantize any name containing `.loop_`. That is 108 MiB of your 8.1 GiB pinned budget you cannot shrink by re-quantizing.

**The loop's real trade:** it converts VRAM *weights* into VRAM *cache*. Per token you pay 2× core-layer compute and 2× KV slots, and 0× extra weights. On a 12 GB card that is the correct direction — which is exactly why a 16.4 GiB model is usable here at all.

---

## 3. Why the `-ot` split is right, quantified

Per token, a core-layer byte is read **3×**; an outer-layer byte is read **1×**. So core VRAM is worth 3× outer VRAM, and the offload should dump outer experts first. `observed`: the committed split offloads `8.31 GiB` / keeps `8.10 GiB`, against a naive `--n-cpu-moe` which would evict 6 of the 12 core layers.

`inferred`: at the current split, DDR4 weight traffic is `~8.31 GiB/token` at 1× (plus MoE sparsity, below). Had those same bytes been taken from the core instead, it would be `~24.9 GiB/token`. Same offload size, 3× the PCIe/DRAM bill. The heuristic in Section 3 of the project README is sound, not folklore.

### The 4-layer twist nobody mentioned

`observed` in the local GGUF: layers **20–23** carry `Q8_0` experts (`1,082,916,864 B` each) while layers **0–19** carry `NVFP4` (`573,309,952 B` each). Ratio `1.889` = 8.5/4.5 bits, and `ffn_*_exps.scale` has exactly `count: 20` — independent confirmation.

Consequence: **4.03 GiB of the 8.31 GiB DDR4 payload is just those four layers** (48.5%). If VRAM budget ever needs to move, that is the lever — but those four layers are precisely where Unsloth spent bits to protect output quality, so trading them back to NVFP4 buys ~2.2 GiB and costs exactly the part of the model you least want degraded.

---

## 4. Consequences worth knowing

1. **State save is disabled for this arch.** `llama_arch_supports_save()` returns `false` with the comment *"the loop tensors are not saved and the cache slots are expanded at load"* (`observed`, `llama-arch.cpp`). The in-RAM prefix cache still works — the observed `0.18 s` identical-repeat in `warmup_20261121_224721.json` is unaffected — but a 20K-token prefill **cannot be written to disk and reloaded**. The README's "never restart the server mid-session" rule is structural, not just VRAM hygiene.
2. **No RoPE at all.** `llama_model_rope_type()` returns `LLAMA_ROPE_TYPE_NONE`; `rope.dimension_count = 0` in the local GGUF. Position enters through a log-scaled multiplier on Q and the relative-key branch (`log_scale_floor 8192`, `alpha 0.1`) plus a learned 16×1024 relative-bias table, with L2 clipping at `22.627`. There is no YaRN/rope-scaling knob to extend context — 32K works because the layout allows it, not because a scaling factor can be turned up.
3. **Only 8 of 48 slots are full-length.** `observed` from the local file: `attn_norm` count `20`, `attn_q/k/v_inp_norm` count `4`, `attn_k_conv_proj` count `4` — i.e. 20 sliding-window layers (`1024`) and 4 global, matching `local_layer_ids`. The repeated core contains 2 global layers, so the fold gives **40 SWA slots + 8 global slots**.
   `inferred`: at 32K with `q4_0` KV that is `8 × 2048 × 32768 × 0.5625 B ≈ 302 MB` global plus `40 × 2048 × 1024 × 0.5625 B ≈ 47 MB` SWA ≈ **349 MB**. At 8K the same arithmetic gives 119 MiB against the observed `146 MiB` KV/RS allocation — agreement within ~25%, remainder being recurrent state and padding.
4. **No adaptive depth.** `loop.varying = false` and the graph runs `n_passes` unconditionally. There is no early-exit or "think harder" control; 3 is the model, not a setting.
5. **Mixed batch is off** (`llm_arch_supports_mixed_batch` → `false`). With `-np 1` this is moot; it does mean parallel slots would not batch the way a dense model does.

---

## 5. Correction to earlier framing

In the 2026-11-30 SenseNova report and in conversation I described Inkling 2 Mini as using the **Sinkhorn / hyper-connection** mechanism, on the strength of generic `HYPER_CONNECTION_COUNT` and `SINKHORN_ITERATIONS` keys existing in `llama-arch.h`.

`observed` now: **Inkling does not use Sinkhorn.** There is no doubly-stochastic normalisation anywhere in `inkling2-loop.cpp`. It uses single-head attention over the previous pass's residual bank plus a rank-64 `tanh` gate. The Sinkhorn keys belong to a different architecture. The generic loop socket is real (`loop.start/end/count/gate_rank/varying` are now standard GGUF keys), but "looped" covers at least two mechanically distinct designs, and this is the cheaper of the two to implement.

---

## 6. If this model were re-quantized for 12 GB

`documented` upstream sizes (`unsloth/Inkling-2-Mini-GGUF`): `UD-Q2_K_XL` 9.14 GB, `UD-IQ2_XXS` 8.49 GB, `UD-IQ3_XXS` 11.66 GB, `UD-Q3_K_XL` 13.63 GB, `UD-Q4_K_M` 16.61 GB, `UD-Q4_K_XL` 17.63 GB.

Against the `11,059 MB` headroom line, only the two 2-bit variants fit entirely in VRAM with room for a 32K cache. That is why the current answer is the hybrid split at Q4 rather than a smaller all-in-VRAM quant: the observed `15.4–16.2 tok/s` comes from keeping the 3×-weighted core resident, and a 2-bit core would put the most-reused weights at the lowest precision. No recommendation is made here — this is a description of the trade, not a proposal.

---

`~1,150 words | ~5 min read`

**Staleness:** architecture facts are read from merged source at `29b52d3` and are stable. Runtime/quant availability claims are `documented` as of 2026-11-30 — re-check `unsloth/Inkling-2-Mini-GGUF` after **2026-12-30** (`⚠️ STALE — re-verify`).
