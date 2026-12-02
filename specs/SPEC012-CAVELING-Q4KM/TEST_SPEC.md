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
