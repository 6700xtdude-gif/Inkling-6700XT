# SPEC012 — `Caveling-2-Mini-Q4_K_M` + DSpark `n-max 2` on `b12917` (Zero-CU Shootout)

**spec_id:** SPEC012-CAVELING-Q4KM · **version:** 1.0 · **created:** 2026-12-02 (frozen before any GPU battery)
**author:** AGY (ordered by 6700XT after `SPEC011` proved `Q4G32/Q2G32` hits `31.01 t/s` @ `15/20` while `NVFP4` holds `17/20` @ `23.11 t/s`).
**bars to beat:**
- **Quality Champion (`V2-5`):** `Caveling-2-Mini-NVFP4` + DSpark `n-max 2` = **`17/20 @ 23.11 t/s`**, `291.1 s` wall, `10.387 GiB` VRAM, `60.2%` accept.
- **Speed Pick (`S11-3`):** Forged `Q8Attn` (`Q4G32/Q2G32`) + DSpark `n-max 2` = **`15/20 @ 31.01 t/s`**, `289.4 s` wall, `9.111 GiB` VRAM, `70.7%` accept.

**engine:** `llama.cpp 1.1.0-dev b12917` (`commit b9073e548`), `llama-server.exe` SHA-256 `DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93`.
**seed:** `6700` everywhere. **temp:** `0.0`. **context:** `32K`, `q4_0` K+V, `-fa 1`, `--load-mode none`, `-ngl 99`, `--jinja`.

---

## 1. Question

`SPEC011` isolated two facts (`observed`):
1. Dropping outer experts to 2-bit (`Q2_G32`) cost 2–5 gates (`17/20 -> 12–15/20`).
2. Replacing `NVFP4` with native 4-bit block math boosted RDNA 2 Vulkan decode speed `+25%` nodraft and `+35%` with DSpark (acceptance `60.2% -> 70.7–79.1%`).

Caveman's official `Caveling-2-Mini-Q4_K_M.gguf` (`17.124 GiB` / `18.40 GB`, `imatrix`-calibrated, `0 CU`) has **zero 2-bit outer experts** (`7.831 GiB` `Q4_K/Q5_0/Q8_0` parked in 64 GB DDR4 via `-ot`) AND **zero `NVFP4` Vulkan tax** (`9.293 GiB` model in VRAM under `-ot` + `0.36` KV + `0.86` compute `-ub 128` + `0.37` DSpark = `~10.88 GiB`, under `11.5 GiB`).

- **H1 (New Undisputed Champion):** `S12-2` (`Q4_K_M + DSpark n-max 2`) holds **`>= 17/20`**, stays **`<= 11.5 GiB`** peak VRAM, AND beats `V2-5`'s **`23.11 t/s`** cleanly.
- **H0 (`V2-5` stands):** Either `Q4_K_M` drops below `17/20`, spills past `11.5 GiB`, or fails to beat `23.11 t/s` → `V2-5` (`NVFP4 + DSpark`) stays Quality Champion and `S11-3` (`31.01 t/s`) stays Speed Pick.

---

## 2. Frozen Build Record (Re-verify SHA-256 at Preflight)

| File | Size | SHA-256 |
| --- | --- | --- |
| `C:\models\Caveling-2-Mini-Q4_K_M.gguf` | `18,398,579,616 B` (`17.135 GiB`) | `AAB63D16DAC44B32F57D53AA1982E9F18F130B88B992C10539F24FEEE87CD254` |
| `C:\models\dspark-Caveling-2-Mini-Q8_0.gguf` | `404,128,928 B` (`0.365 GiB`) | `A042EF0A944DA93159CA28A31537098A80421E26DFF6DE577598BEC08182EA87` |
| `C:\llama.cpp\llama-server.exe` (`b12917`) | — | `DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93` |

---

## 3. Cells (Strictly Serial, ~15 min total)

Shared flags: `-ngl 99 -c 32768 -np 1 -ub 128 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080` + `-ot 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU'`.

| Order | Cell Label | DSpark | Comparison Target |
| --- | --- | --- | --- |
| 0 | **PRETEST-S12** | `n-max 2` (`-ngld 99`) | Health 200 + 16-tok sanity + confirm peak VRAM ≤ 11.5 GiB (if > 11.5 GiB, try `-ub 96` contingency; else abort). |
| 1 | **S12-1-q4km-nodraft** | none | Pure `NVFP4 -> Q4_K_M` delta vs `V2-4` (`17/20 @ 19.44 t/s`, `9.52 GiB`). |
| 2 | **S12-2-q4km-dspark2** | `n-max 2` (`-ngld 99`) | **Main event** vs **`V2-5` (`17/20 @ 23.11 t/s`, `291.1 s`, `10.39 GiB`)**. |

Battery per cell (sealed SPEC003 gates runner verbatim):
```powershell
uv run python colab/run_spec003_gates.py --base-url http://127.0.0.1:8080 --label SPEC012-<cell> --max-tokens 2048 --timeout 180
```
- Raw JSONs land in `reports/spec003_gates_SPEC012-<cell>.json`.
- Token-weighted DSpark acceptance logged from serve `.err.log`.

---

## 4. Watch Conditions & Hard Limits

- Standing Event Log sweep between every cell (0 faults required; any `atieclxx`/`amdkmda`/WHEA/`6008` or unexpected exit → HALT & log `STATUS: ABORTED`).
- Clean server stop between cells (`GPU_LANE_CLEAR`).
- No README/FACTS/DIGEST/git push; write `reports/SPEC012_CAVELING_Q4KM_RESULT_2026-12-02.md`, append below + to `CREW_BOARD.md`, hold verdict for 6700XT.

---

## Result log (append-only)

_(OpenCode appends observed preflight, pretest, and cell results below.)_

### [OPENCODE @ 2026-12-02 15:20] — PRETEST + 2-CELL SHOOTOUT COMPLETE (all `observed`)

**Preflight (§2):** SHA-256 re-verified 3/3 exact (Q4_K_M `AAB63D16…87CD254` @ `18,398,579,616 B`, dspark `A042EF0A…82EA87`, `llama-server.exe` `DDCDAEF9…529BB93`); lane clear; baseline sweep 0.

**PRETEST-S12: PASS at `-ub 128`.** Drafter loads clean (`has_markov_context=true`), `/health` 200, 16-tok sanity @ `23.37 t/s` (10/10 accept), **`11.068 GiB` dedicated** → under the `11.5 GiB` gate; `-ub 96` contingency NOT needed. Clean stop, sweep 0.

| Cell | DSpark | Score | Mean t/s | Wall | Peak VRAM | Accept | Fails |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S12-1-q4km-nodraft | none | **16/20** | 20.79 | 319.2 s | 10.204 GiB | — | `06/09/13/18` |
| S12-2-q4km-dspark2 | n-max 2 | **16/20** | **25.08** | 292.2 s | 11.075 GiB | 58.9% (3,660/6,216) | `06/09/12/18` |

**H1 REJECTED on the quality criterion — H0 stands, but narrowly.** S12-2 beats V2-5's speed (`25.08` vs `23.11 t/s`, +8.5%) and holds VRAM (`11.075` ≤ `11.5 GiB`, the tightest of the series, growth `0.009`), but scores **one gate short** of the `17/20` bar (marginal fails: S12-1 `G2-13`, S12-2 `G2-12` — DSpark fail-set shuffle observed all day; `06/09/18` persistent). **V2-5 remains Quality Champion; S11-3 remains Speed Pick; Q4_K_M + DSpark is the best zero-CU middleweight** (stock GGUF, no forge, `16/20 @ 25.08 t/s`, `292.2 s`).

Findings: (a) outer-expert precision dose-dependence confirmed a third time — NVFP4 outer `17/20`, K-quant outer `16/20`, QAD-healed Q2 outer `12–15/20`; (b) `Q4_K_M` nodraft decode `20.79 t/s` = **+7% over NVFP4** (`19.44`) — the NVFP4 Vulkan tax is real but small vs the forge's `Q4_0` +25%; (c) DSpark lift on Q4_K_M `+20.6%` at `58.9%` accept ≈ its NVFP4 behavior (`+18.9%`, `60.2%`) — the drafter only loves the forge builds (`79.1%`); (d) VRAM headroom only `0.43 GiB` — fine for a benchmark, tight for a shared-desktop daily driver.

**Watch integrity:** strictly serial, clean stops, §4 sweeps after every cell — **all 0 faults**, no mid-battery exits, zero ops deviations, watch window `15:03–15:17`, `GPU_LANE_CLEAR` at `15:17:57`. Disclosure: serve logs carry the `serve_spec010_` filename prefix (sealed launcher reused verbatim, flags byte-identical; no new scripts written).

**Raw:** `reports/spec003_gates_SPEC012-S12-{1,2}-*.json`, `reports/gates_console_SPEC012-S12-*.log`, `reports/serve_spec010_{PRETEST-S12,S12-1,S12-2}_20261202_*.log`. **Full report:** `reports/SPEC012_CAVELING_Q4KM_RESULT_2026-12-02.md`. No README edits, no commits — verdict held for 6700XT.
