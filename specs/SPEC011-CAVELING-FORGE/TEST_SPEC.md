# SPEC011 — Hammer-Forged Caveling-2-Mini (`Q4G32/Q2G32` + Lossless `BF16` Attention) + DSpark on `b12917`

**spec_id:** SPEC011-CAVELING-FORGE · **version:** 1.0 · **created:** 2026-12-02 (frozen before any Colab CU spend)
**author:** AGY (ordered by 6700XT after reviewing `SPEC010 v2` morning brief `reports/SPEC010_V2_MORNING_BRIEF_2026-12-02.md`).
**preceding benchmark to beat:** `SPEC010 v2` `V2-5` (`Caveling-2-Mini-NVFP4.gguf` + `dspark-Caveling-2-Mini-Q8_0.gguf`, `n-max 2`, `-ub 128`, `-ot` outer DDR4, 32K `q4_0` KV, `llama.cpp b12917`) = **`17/20 @ 23.11 tok/s`**, **`291.1 s`** battery wall, **`10.387 GiB`** peak VRAM, **`60.2%`** DSpark accept (`reports/spec003_gates_SPEC010-V2-5-caveling-dspark2.json`).
**engine (serve side):** `llama.cpp 1.1.0-dev b12917` (`commit b9073e548`), `llama-server.exe` SHA-256 `DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93`, `ggml-vulkan.dll` SHA-256 `6C26D1545DF2B54DAA392540821D1BF6582DD00FAAC0A2E6F0C0AA7E64001508`.
**seed:** `6700` everywhere. **temp:** `0.0`. **context:** `32K`, `q4_0` K+V, `-fa 1`, `--load-mode none`, `-ngl 99`, `--jinja`.

---

## 1. Question

`SPEC010 v2` proved two things on `llama.cpp b12917` (`observed`):
1. **Caveling-2-Mini (`NVFP4`)** holds **`17/20`** (`06/09/18` only, zero rambling) and hits **`23.11 tok/s`** with DSpark `n-max 2` (`10.39 GiB` VRAM, `291.1 s` wall).
2. **Our RDNA 2 `Q4G32/Q2G32` expert layout** (on Old Inkling) runs **`26.56 tok/s`** without draft and **`32.23 tok/s`** with DSpark `n-max 2` (`74.0%` accept)—roughly **`+37–40%` faster** on RDNA 2 Vulkan than `NVFP4`.

**SPEC011 hypothesis:** Forging `caveman-so/caveling-2-mini` into our RDNA 2 `Q4G32/Q2G32` layout—while preserving **all 168 Caveman-tuned attention projections untouched in lossless `BF16`** (plus a `Q8_0`-attention control from the exact same forge)—combines Caveling's **`17/20`** quality with our `Q4_0`/`Q2_0` RDNA 2 decode speed, beating **`V2-5`'s `23.11 tok/s`** toward **`~28–33+ tok/s`** under `11.5 GiB` VRAM.

- **H1 (New Overall Champion):** `S11-2` (`BF16Attn + DSpark n-max 2`) or `S11-3` (`Q8Attn + DSpark n-max 2`) holds **`>= 17/20`**, clears **`G1 <= 11.5 GiB`** peak dedicated VRAM (`growth <= 0.15 GiB`), AND beats **`V2-5` (`23.11 tok/s`)** cleanly.
- **H0 (`V2-5` stands):** Either `Q2_G32` outer experts erode Caveling's loop-cure (`< 17/20`) or the speed gain fails to beat `V2-5` → `Caveling-2-Mini-NVFP4 + DSpark n-max 2` (`0 CU`, already on disk) remains the daily-driver champion.

---

## 2. Forge Recipe & Provenance (0-CU Verified, Already Staged on Drive)

- **Source checkpoint:** `caveman-so/caveling-2-mini` (`19.53 GB` mixed `NVFP4/MXFP8 + BF16`, Apache-2.0).
- **Forge script:** `colab/spec011_forge.py` (Drive ID `136YMa9QB5AA1BjLJh7meLpEP5dlnFYfS`, `py_compile` exit 0, `--mock-test --profile spec011` 100% PASS, disk-offloaded Layer 3 `max_abs_diff=0.000000`).
- **1-click Colab notebook:** `colab/SPEC011_Caveling2_Colab_QAD.ipynb` (Drive ID `1utev8QgkOOdOxrUV5tyxvfsfICg-VTCZ`, URL `https://colab.research.google.com/drive/1utev8QgkOOdOxrUV5tyxvfsfICg-VTCZ`).
- **Output folder on Drive:** `Gemini_Research_Bridge/SPEC011_Caveling2_QAD/` (manifest + `forge_stats_*.json` + 2 GGUFs).
- **Runtime tier & depth (6700XT picks in Cell 1 before clicking Play):**
  - `--canary` (`8` steps/layer, `8` prompts, `seq_len 256`, T4 or L4, ~2–4 CU, ~45–75 min wall — shipped provenance parity), **OR**
  - `--full` (`40` steps/layer, `64` prompts, `seq_len 512`, L4 or A100, ~17 CU out of 180+ CU — full QAD healing on Caveling's activations).
  - Exact mode (`--canary` vs `--full`), GPU tier, wall time, revert count, and export SHA-256s will be recorded in the Result log below upon homecoming.

| Export (from 1 forged BF16 intermediate) | Core (`blk.6–17`, 3×) | Outer (`blk.0–5,18–23`, 1×) | 168 Tuned Attn Projections | Other Dense / Emb+Out | Est. File Size |
| --- | --- | --- | --- | --- | --- |
| **`Caveling-2-Mini-SPEC011-BF16Attn-Q4G32-Q2G32.gguf`** | `q4_0` (QAD) | `q2_0` (TYPE_42, QAD) | **`BF16` (100% lossless)** | `Q8_0` / `Q6_K` | `~11.7–11.9 GiB` |
| **`Caveling-2-Mini-SPEC011-Q8Attn-Q4G32-Q2G32.gguf`** | `q4_0` (QAD) | `q2_0` (TYPE_42, QAD) | `Q8_0` | `Q8_0` / `Q6_K` | `~11.1 GiB` |

*(Exact 168 attention tensors locked per layer `0..23`: `attn_gate.weight`, `attn_k.weight`, `attn_output.weight`, `attn_q.weight`, `attn_rel.weight`, `attn_sink_proj.weight`, `attn_v.weight` — verified against `Caveling-2-Mini-NVFP4.gguf` header.)*

---

## 3. Serve-Side Cells on SANDBOX (Strictly Serial, After Drive Homecoming + SHA-256 Match)

Shared flags every cell: `-ngl 99 -c 32768 -np 1 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080` plus loop-pinned `-ot 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU'`.
DSpark draft flags (when active): `-md C:\models\dspark-Caveling-2-Mini-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 -ngld 99`. *(Draft depth `n-max 2` locked per `SPEC010 v2` verdict.)*

| Order | Cell Label | Model | `-ub` | DSpark | Comparison Target |
| --- | --- | --- | --- | --- | --- |
| 0 | **PRETEST-S11** | `SPEC011-BF16Attn` | `128` | `n-max 2` | Health 200 + 16-tok sanity + confirm peak VRAM ≤ 11.5 GiB + clean stop. |
| 1 | **S11-1-bf16attn-nodraft** | `SPEC011-BF16Attn` | `128` | none | Pure `NVFP4 -> Q4G32/Q2G32` delta vs `V2-4` (`17/20 @ 19.44 t/s`, `9.52 GiB`). |
| 2 | **S11-2-bf16attn-dspark2** | `SPEC011-BF16Attn` | `128` | `n-max 2` | **Primary moonshot** vs **`V2-5` (`17/20 @ 23.11 t/s`, `291.1 s`, `10.39 GiB`)**. |
| 3 | **S11-3-q8attn-dspark2** | `SPEC011-Q8Attn` | `128` | `n-max 2` | Single-lever attention precision check (`BF16` vs `Q8_0` on the 168 tuned projections) + extra VRAM/speed headroom. |
| 4 | **S11-4-q8attn-nodraft** *(conditional)* | `SPEC011-Q8Attn` | `128` | none | Run ONLY if `S11-3` score differs from `S11-2` (to isolate `Q8_0` attention vs DSpark). |

Battery per cell (sealed SPEC003 gates runner verbatim):
```powershell
uv run python colab/run_spec003_gates.py --base-url http://127.0.0.1:8080 --label SPEC011-<cell> --max-tokens 2048 --timeout 180
```
- Raw JSONs land in `reports/spec003_gates_SPEC011-<cell>.json`.
- Token-weighted DSpark acceptance logged from each serve `.err.log` (same regex sum as `SPEC010 v2`).

---

## 4. Watch Conditions, Crash Protocol & Hard Limits

- **Colab launch:** 6700XT launches the notebook under his own Google login and clicks **Runtime → Disconnect and delete runtime** immediately after `ALL DONE`.
- **Preflight before any GPU cell:** re-verify SHA-256 of both downloaded GGUFs against the Colab `export_manifest_*.json`, plus `dspark-Caveling-2-Mini-Q8_0.gguf` (`A042EF0A…82EA87`) and `llama-server.exe` (`DDCDAEF9…529BB93`).
- **Between-cell Event Log sweep (frozen):** `Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddMinutes(-25)} -ErrorAction SilentlyContinue`. Any `atieclxx`/`amdkmda`/WHEA/`6008` fault or unexpected server exit → HALT, log `STATUS: ABORTED`, no auto-retry.
- **No README/FACTS/DIGEST/git push** during the serve battery; seal raw JSONs + report + `CREW_BOARD.md` append and hold verdict for 6700XT.

---

## Result log (append-only)

_(Colab forge provenance and SANDBOX serve-side cell results appended below; no hand-typed numbers.)_

- **2026-12-02 Colab Forge Provenance & Homecoming (AGY, 0 GPU, all `observed`):**
  - Executed by 6700XT on Colab Pro **L4 GPU** (`22.5 GB` VRAM, `53 GB` RAM, `2.33 CU/hr`), **`--full`** (`40` steps/layer, `64` prompts, `seq_len 512`, `--profile spec011`, seed `6700`). Total CU spent: **`11.22 CU`** (`184.73 -> 173.51` left). Runtime disconnected and deleted cleanly immediately after `ALL DONE`.
  - `forge_stats_full.json`: **24/24 layers forged with `0/24` reverts** (`0/12` core, `0/12` outer; GPU forge time `15.5 min`). Core `Q4_G32` mean loss **`0.02335 -> 0.02140` (`-8.4%`)**; Outer `Q2_G32` mean loss **`0.44528 -> 0.20282` (`-54.5%`)**.
  - Both GGUFs pulled from Drive (`SPEC011_Caveling2_QAD`, folder `1Y3Z1o17_U6j3UnobDH8s5tmQoFXf6B1D`) into `C:\models\` and **SHA-256 verified** against `export_manifest_full.json`:
    1. `C:\models\Caveling-2-Mini-SPEC011-BF16Attn-Q4G32-Q2G32.gguf` — **`11.670 GiB`**, SHA-256 `71e319b5fdc7b2654b21fd8476159dd9802317a0851dee416983e7702df55e1e` (Drive ID `1qcqmLLLg8OHLGSVc3yzAP05_ZzpjCMuQ`). Header verified: `704` tensors, **`168` `BF16` attention projections untouched**, `24` `q4_0` core, `24` `TYPE_42` outer, `2` `Q6_K` emb/out, `8` `Q8_0` dense, `478` `F32`.
    2. `C:\models\Caveling-2-Mini-SPEC011-Q8Attn-Q4G32-Q2G32.gguf` — **`11.106 GiB`**, SHA-256 `5cd30ca92bc2db034ef9c8b64f5a62b7cff965f1e92a1a9ac61d777091bd4f1d` (Drive ID `1xoRnDSsN_MYdU2-061-M9MnSGVwGIisg`). Header verified: `704` tensors, `0` `BF16` attention (`176` `Q8_0`), `24` `q4_0` core, `24` `TYPE_42` outer, `2` `Q6_K` emb/out, `478` `F32`.
  - GPU lane 100% clear for OpenCode to run `PRETEST-S11` and `S11-1..S11-3` (+ conditional `S11-4`).

- **2026-12-02 14:47 SANDBOX Serve-Side Cells (OpenCode, all `observed`, strictly serial, b12917, seed 6700, `-ub 128` everywhere):**
  - Preflight: SHA-256 re-verified **5/5 exact** (both SPEC011 GGUFs + dspark + `llama-server.exe` + `ggml-vulkan.dll`); lane clear; baseline sweep 0.
  - **PRETEST-S11: PASS** — BF16Attn + dspark2 loads clean (`has_markov_context=true`), `/health` 200, 16-tok sanity @ `36.50 t/s` (10/10 draft accept), `9.670 GiB` dedicated → under gate, `-ub 128` locked. Clean stop, sweep 0.
  - | Cell | DSpark | Score | Mean t/s | Wall | Peak VRAM | Accept | Fails |
    | --- | --- | --- | --- | --- | --- | --- | --- |
    | S11-1-bf16attn-nodraft | none | **12/20** | 24.33 | 639.1 s | 8.806 GiB | — | `01/04/06/09/15/16/18/19` |
    | S11-2-bf16attn-dspark2 | n-max 2 | **13/20** | 31.21 | 379.5 s | 9.678 GiB | 79.1% (7,428/9,388) | `01/06/09/10/12/15/18` |
    | S11-3-q8attn-dspark2 | n-max 2 | **15/20** | 31.01 | 289.4 s | 9.111 GiB | 70.7% (5,241/7,408) | `04/06/09/18/19` |
    | S11-4-q8attn-nodraft *(conditional: 15 ≠ 13)* | none | **13/20** | 26.48 | 472.6 s | 8.241 GiB | — | `01/06/09/12/15/18/19` |
  - **H1 REJECTED on quality; speed leg CONFIRMED.** Neither export holds V2-5's `17/20` (best: S11-3 at `15/20`), but both beat its speed decisively (`31.0–31.2 t/s` vs `23.11`, at `9.1–9.7 GiB`; drafter accept jumps `60.2% → 79.1%` on the Q4G32/Q2G32 target). **H0 stands: V2-5 (NVFP4 + dspark2) remains champion.**
  - Isolation findings: the outer-expert swap (`NVFP4 → QAD-healed Q2_G32`) is the quality culprit (**17 → 12–15**, rambling `length` fails return); **Q8_0 attention beat lossless BF16 in both configs** (`15>13`, `13>12` — observed; cause `hypothesis`); DSpark is mildly quality-positive on the forge builds (net +1/+2 gates, fail sets shift). `06/09/18` fail in every S11 cell.
  - Watch integrity: clean server stop between every cell, §4 sweep after every cell — **all 0 faults**, no mid-battery exits, no ops deviations. Watch window `14:09–14:47`. GPU lane left clear. Disclosure: serve logs carry the `serve_spec010_` filename prefix (sealed launcher reused verbatim, flags byte-identical; no new scripts written).
  - **Raw:** `reports/spec003_gates_SPEC011-S11-{1..4}-*.json`, `reports/gates_console_SPEC011-S11-*.log`, `reports/serve_spec010_*_20261202_*.log`. **Full report:** `reports/SPEC011_CAVELING_FORGE_RESULT_2026-12-02.md`. No README edits, no commits — verdict held for 6700XT.
