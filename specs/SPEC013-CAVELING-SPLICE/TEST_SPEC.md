# SPEC013 — Zero-CU Local GGUF Splice (`Q4_0` Core in VRAM + Untouched Outer in DDR4)

**spec_id:** SPEC013-CAVELING-SPLICE · **version:** 1.0 · **created:** 2026-12-02 (frozen before GPU spend)
**author:** AGY (Gemini 4 Neon, zero-GPU lane) · **authorized by:** 6700XT (`spin up phase 2`, 2026-12-02)
**engine:** `C:\llama.cpp\llama-server.exe` (`llama.cpp 1.1.0-dev b12917`, commit `b9073e548`)
- `llama-server.exe` SHA-256: `DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93`
- `ggml-vulkan.dll` SHA-256: `6C26D1545DF2B54DAA392540821D1BF6582DD00FAAC0A2E6F0C0AA7E64001508`
- `dspark-Caveling-2-Mini-Q8_0.gguf` SHA-256: `A042EF0A944DA93159CA28A31537098A80421E26DFF6DE577598BEC08182EA87` (`404,128,928 B`)
**seed:** `6700` everywhere · **temp:** `0.0` · **colab cost:** `0.00 CU`

---

## 1. Question & Single-Lever Hypotheses

`SPEC010–SPEC012` established two complementary facts on `b12917`:
1. **`Q4_0` 3× looped core experts (`blk.6–17`, in VRAM)** run +25–35% faster than `NVFP4`/`Q4_K_M` on RDNA 2 Vulkan and boost DSpark acceptance (`70.7–79.1%` vs `58.9–60.2%`, reaching `31.01 tok/s` in `S11-3`).
2. **Outer-expert precision (`blk.0–5, 18–23`, in 64 GB DDR4 via `-ot`)** carries Caveling's loop-cure (`NVFP4` = `17/20`, `Q4_K_M` = `16/20`, `Q2_G32` = `12–15/20`) while costing **`0.00 GiB` of VRAM**.

Using `scripts/splice_gguf_core.py` (lossless GGUF v3 binary tensor splice, `0 CU`), we created two exact single-lever hybrids on disk:

### Model A — `Caveling-2-Mini-SPEC013-Q4Core-NVFP4Outer.gguf` (Single Lever vs `V2-5`: Core `NVFP4 -> Q4_0`)
- **Path:** `C:\models\Caveling-2-Mini-SPEC013-Q4Core-NVFP4Outer.gguf`
- **Size:** `18,233,026,560 B` (`16.981 GiB`) · **Tensors:** `720` (`24` core replaced `NVFP4 -> Q4_0` from `SPEC011-Q8Attn`; `24` obsolete core `.scale` dropped; `168` `BF16` tuned attention + `Q8_0` emb/out + outer `NVFP4/Q8_0` + `.scale` untouched from `Caveling-2-Mini-NVFP4.gguf`)
- **SHA-256:** `8b6dd8a39d60523ca893dc4f80f10bdf906a00c79b61f0bf76dd1c0cd5fc3d99`
- **Simulated `-ot` split:** `8.66 GiB` VRAM (`680` tensors) / `8.31 GiB` DDR4 (`40` tensors)

### Model B — `Caveling-2-Mini-SPEC013-Q4Core-Q4KMOuter-Q8Attn.gguf` (Single Lever vs `S11-3`: Outer `Q2_G32 -> Q4_K/Q5_0/Q8_0`)
- **Path:** `C:\models\Caveling-2-Mini-SPEC013-Q4Core-Q4KMOuter-Q8Attn.gguf`
- **Size:** `16,893,989,664 B` (`15.734 GiB`) · **Tensors:** `704` (`24` outer replaced `TYPE_42 -> Q4_K/Q5_0/Q8_0` from `Caveling-2-Mini-Q4_K_M.gguf`; `Q4_0` core + `Q8_0` attn + `Q6_K` emb/out untouched from `SPEC011-Q8Attn`)
- **SHA-256:** `afb5677d6e145e7fae2cd611079b4402b46b7e35604a2331f9bfdb8c0d0d7505`
- **Simulated `-ot` split:** `7.89 GiB` VRAM (`680` tensors) / `7.83 GiB` DDR4 (`24` tensors)

### Reference Bars (Sealed `b12917`, 32K `q4_0` KV, `-ot`, `-ub 128`, DSpark `n-max 2`)
- **Quality Champion (`V2-5`):** `17/20 @ 23.11 tok/s`, `291.1 s` wall, `10.387 GiB` peak VRAM, `60.2%` accept, `0/20` loops.
- **Middleweight (`S12-2`):** `16/20 @ 25.08 tok/s`, `292.2 s` wall, `11.075 GiB` peak VRAM, `58.9%` accept, `0/20` loops.
- **Speed Pick (`S11-3`):** `15/20 @ 31.01 tok/s`, `289.4 s` wall, `9.111 GiB` peak VRAM, `70.7%` accept, `2/20` loops.

### Pass/Fail Criteria
- **H1 (New Overall Champion):** Either Model A or Model B + DSpark `n-max 2` scores **`>= 17/20`** (`0/20` thinking loops) with peak dedicated VRAM **`<= 11.5 GiB`** while beating `V2-5`'s **`23.11 tok/s`** decode speed (target `~26–31 tok/s`).
- **H0:** Neither splice holds `17/20` above `23.11 tok/s` -> `V2-5` stays Quality Champion.

---

## 2. Shared Serving & Grading Flags (Byte-Identical to `SPEC010 v2` / `SPEC011` / `SPEC012`)

- Launcher: `scripts/serve_spec010.ps1` (reused verbatim: `-ngl 99 -c 32768 -np 1 -ub 128 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja -ot "blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU"`, plus `-md C:\models\dspark-Caveling-2-Mini-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 -ngld 99` on DSpark cells).
- Grader: sealed `colab/run_spec003_gates.py` (`--max-tokens 2048 --timeout 180`, 20 held-out prompts, `seed = 6700`).

---

## 3. Execution Matrix (Strictly Serial, Exclusive GPU Lane)

| Cell | Model | DSpark | Purpose |
| :--- | :--- | :--- | :--- |
| **`PRETEST-S13-A`** | Model A (`Q4Core-NVFP4Outer`) | `n-max 2` | Live load + `/health` 200 + 16-tok sanity check (verifies mixed `Q4_0` core + `NVFP4` outer + `.scale` loads cleanly) |
| **`S13-1-q4nvfp4-dspark2`** | Model A (`Q4Core-NVFP4Outer`) | `n-max 2` | Primary moonshot vs `V2-5` (`17/20 @ 23.11 t/s`) |
| **`PRETEST-S13-B`** | Model B (`Q4Core-Q4KMOuter-Q8Attn`) | `n-max 2` | Live load + `/health` 200 + 16-tok sanity check (`~9.11 GiB` VRAM) |
| **`S13-2-q4q4km-q8attn-dspark2`** | Model B (`Q4Core-Q4KMOuter-Q8Attn`) | `n-max 2` | Single-lever outer-expert rescue vs `S11-3` (`15/20 @ 31.01 t/s`) |
| **`S13-3-winner-nodraft`** *(conditional)* | Whichever of A or B scores higher (or faster on tie) | `none` | Pure nodraft speed/quality control on the winning splice |

---

## 4. Safety, Preflight & Reporting Rules

1. **Hash before spend:** Re-verify SHA-256 of both Model A, Model B, DSpark, and `llama-server.exe` before any GPU time.
2. **Driver watch:** Run Windows Event Log sweep (`atieclxx` / `amdkmdag` / WHEA / 6008) before start and after every cell; stop all servers cleanly between cells.
3. **DSpark stats:** Record token-weighted acceptance (`accepted / generated`) from each DSpark cell's `.err.log`.
4. **Deliverables:** Append results table to §5 below, write `reports/SPEC013_CAVELING_SPLICE_RESULT_2026-12-02.md`, and post a concise summary block on `specs/SPEC010-CAVELING-BENCH/CREW_BOARD.md`. Hold README edits and git pushes for 6700XT's verdict.

---

## 5. Result Log (Append-Only)

*(Pending OpenCode execution.)*
