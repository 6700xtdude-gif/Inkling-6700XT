# Why Memory Moves on the RX 6700 XT — VRAM Ledger, 2026-11-29

Source of truth: `llama.cpp`'s own load accounting at `-lv 4`
(`reports/load_breakdown_*.err.log`), not external counters. External sampling is used
only for the desktop baseline, which llama.cpp cannot see.

Engine: `llama.cpp 1.0.0-dev build 12615 (a818a46f3)`, `llama-server.exe` SHA-256 `4d328c98...`
Model: `Inkling-2-Mini-Q4G32-Q2G32.gguf`, 11.11 GiB, SHA-256 `3666d88d...`
Context: 32768, `-ngl 99`, `-fa 1`, `--load-mode none`, `q4_0` KV

---

## 1. The ledger

| Buffer (MiB) | `-ot` + ub512 | no `-ot` + ub512 | no `-ot` + ub256 | no `-ot` + ub128 |
| --- | --- | --- | --- | --- |
| Vulkan0 model | 7,718.61 | 10,999.11 | 10,999.11 | 10,999.11 |
| Vulkan_Host model | 3,642.83 | 362.33 | 362.33 | 362.33 |
| Vulkan0 KV (32K + SWA) | 355.50 | 355.50 | 355.50 | 355.50 |
| Vulkan0 RS + rotation | 7.40 | 7.40 | 7.40 | 7.40 |
| Vulkan0 compute | 3,391.31 | 3,404.68 | 1,752.01 | **856.99** |
| Vulkan_Host compute | 159.02 | 159.02 | 159.02 | 159.02 |
| **Total asked of VRAM** | **11.47 GiB** | **14.42 GiB** | **12.80 GiB** | **11.94 GiB** |
| Card capacity | 12.00 GiB | 12.00 GiB | 12.00 GiB | 12.00 GiB |

`observed`: the `-ot` configuration asks for 1.11 GiB less than the no-`-ot` one, but the
no-`-ot` + ub512 configuration asks for **2.42 GiB more VRAM than exists**. WDDM does not
refuse that request; it backs the difference with system memory. That is the "memory
moving" — not a llama.cpp bug and not a driver fault, just over-commit being honored.

## 2. Three separate effects, often mistaken for one

1. **Deliberate host offload (`Vulkan_Host`)** — 3.64 GiB when `-ot` sends the outer
   12 single-pass layers' experts to DDR4. Present at both KV types. This is the ~3.7 GiB
   "shared" seen in the residency runs. `observed`.
2. **Compute-buffer size** — driven by `-ub`, not by context or KV. `3,405 -> 1,752 ->
   857 MiB` for `ub 512 -> 256 -> 128`. `observed`. KV for 32K is only 355 MiB total,
   because the architecture splits a 32K non-SWA cache and a 1,536-cell SWA cache.
3. **Desktop/RDP baseline** — measured with no model process running: **1.976 GiB
   dedicated, 4.155 GiB shared** (`Get-Counter '\GPU Adapter Memory(*)\...'`, two LUIDs,
   session `rdp-tcp#0` active). `observed`.

Counter caveat: shared usage read **higher after the model unloaded** (4.155 GiB) than it
did during a loaded run (3.771 GiB total). `inferred`: the counter reflects current driver
residency, not a stable ledger. Always compute deltas inside one session; never compare
absolute shared readings taken minutes apart.

## 3. Budget arithmetic

Capacity `12,288 MiB`. Fixed overhead after the model: KV `355` + RS/rotation `7` +
compute `857` (ub128) = `1,219 MiB`. Desktop `1,976 MiB` under RDP, roughly `1,000 MiB` on
console.

| Session | Model budget | File must be <= |
| --- | --- | --- |
| RDP, ub 128 | 12,288 - 1,219 - 1,976 = `9,093 MiB` | `8.88 GiB` |
| Console, ub 128 | 12,288 - 1,219 - 1,000 = `10,069 MiB` | `9.83 GiB` |
| RDP, ub 512 | 12,288 - 3,767 - 1,976 = `6,545 MiB` | `6.39 GiB` (not reachable) |

So **ub 128/256 is part of the answer, not optional**, and the file has to land under
~8.9 GiB to be RDP-proof.

## 4. What the current file is made of

`reports/tensor_layout_q4g32_q2g32.json`, per-tensor types from the GGUF header:

| Group | Bytes | Share | Type |
| --- | --- | --- | --- |
| Core experts (`blk.6-17`, 3x per token) | 6,561.6 MiB | 57.7% | `q4_0` |
| Outer experts (`blk.0-5,18-23`, 1x) | 3,280.8 MiB | 28.9% | `q2_0` (2.25 bpw) |
| Attention + dense per layer | 794.4 MiB | 7.0% | `Q8_0` |
| Token embedding + output | 760.0 MiB | 6.7% | `Q6_K` |

Experts are 86.6% of the file. Anything that does not touch expert weights cannot move
the size meaningfully — dropping attention from `Q8_0` to `Q4_K` and embeddings from
`Q6_K` to `Q4_K` together saves only ~416 MiB.

## 5. Hard constraint discovered while building the probe map

`ffn_down_exps` is `[1152, 2304, 128]`. `ncols = 1152` is **not divisible by 256**, so
every 256-block type (`q3_K`, `q4_K`, `q2_K`, `iq*`) silently falls back to `q4_0`.
`observed` in `llama_tensor_get_type` output:
`warning: blk.6.ffn_down_exps.weight - ncols 1152 not divisible by 256 (required for type q3_K) -> falling back to q4_0`.

Consequence: the core `down` projection can only be `q4_0` (4.5 bpw) or a 32-block type
such as `q2_0` (2.25 bpw). There is no 3-bit middle ground for that tensor. `gate_up_exps`
is `[2304, 2304, 128]`, which does divide by 256, so `q3_K` works there.

## 6. Options that actually keep everything in VRAM

| Lever | Saves | Cost |
| --- | --- | --- |
| `-ub 512 -> 128` | 2,548 MiB | prompt-processing speed |
| File 11.11 -> 8.61 GiB | 2,541 MiB | quality, mostly on the 3x looped core |
| Console instead of RDP | ~1,000 MiB | none, just log in locally |
| `q4_0` KV (already) | ~315 MiB | none measured |
| Drop `-ot` after the file fits | 3,643 MiB of host buffer | needs the file to fit first |
| Smaller context | ~180 MiB (32K -> 16K) | not worth it; KV is not the problem |

Recommended combination: file ~8.6-8.9 GiB, `ub 128`, `q4_0` KV, no `-ot`, and run on the
console when possible. That puts the whole model and its working set inside the 12 GiB
card with the desktop still alive.
