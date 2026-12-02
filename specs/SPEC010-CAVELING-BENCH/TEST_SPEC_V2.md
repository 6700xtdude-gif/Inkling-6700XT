# SPEC010 v2 — `llama.cpp b12917` Engine Upgrade + Old Inkling & Caveling DSpark Overnight Matrix

**spec_id:** SPEC010-CAVELING-BENCH · **version:** 2.0 · **created:** 2026-12-01 (frozen before any `b12917` GPU battery)
**author:** AGY (ordered by 6700XT: unseal & upgrade `C:\llama.cpp`, plan overnight round of benchmarks on old Inkling + DSpark and Caveling + DSpark, OpenCode crew executes overnight).
**v1 provenance:** `specs/SPEC010-CAVELING-BENCH/TEST_SPEC.md` remains untouched as the sealed `b12615` record (`C1-caveling` = `17/20 @ 13.77 t/s`, `9.59 GiB`).
**engine:** `llama.cpp 1.1.0-dev` **`b12917`** (`commit b9073e548`, Clang 22.1.8 Win64 Vulkan), backup of `b12615` preserved at `C:\llama.cpp.bak_b12615`.
- `C:\llama.cpp\llama-server.exe` SHA-256: `DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93`
- `C:\llama.cpp\ggml-vulkan.dll` SHA-256: `6C26D1545DF2B54DAA392540821D1BF6582DD00FAAC0A2E6F0C0AA7E64001508`

**seed:** `6700` everywhere. **temp:** `0.0`. **context:** `32K`, `q4_0` K+V, `-fa 1`, `--load-mode none`, `-ngl 99`, `--jinja`.

---

## 1. Questions Answered Overnight (Zero CU)

1. **Pure engine gain (`b12615 -> b12917`, 302 commits):** Does `b12917` (which adds `#32898` Vulkan FA compact bias for Inkling 2 Mini, `#32948` leaner Inkling loop graph, `#30190` Vulkan FA verify/GQA folding, `#32528` AMD Vulkan MMQ speedup) speed up the **old `11.11 GiB` Inkling anchor** and/or **Caveling-NVFP4** while holding their `14/20` and `17/20` scores?
2. **Old Inkling (`11.11 GiB` Q4G32/Q2G32) + DSpark (`0.365 GiB`):** Now that `b12917` includes PR `#32218` (`feat: Inkling 2 DSpark support`, `joint_proj.weight [5120, 768]`), what real decode speedup (`tok/s`) and wall-time drop does `--spec-type draft-dspark` deliver at `n-max 2` and `n-max 4` on the shipped anchor—and does accuracy hold `14/20`?
3. **Caveling-2-Mini NVFP4 (`16.97 GiB`) + DSpark (`0.365 GiB`):** Does DSpark recover (or beat!) the `~20%` `NVFP4` speed tax (`13.77 t/s -> ?`) while holding **`17/20`** at `0 CU`?

---

## 2. Frozen Build Record (Re-verify SHA-256 at Preflight)

| File | Size | SHA-256 |
| --- | --- | --- |
| `C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf` (old anchor) | `11,925,312,288 B` (`11.106 GiB`) | `3666D88D70FF8465142B3EFC38E05EE7E8135BFDE08B79086EC372858677F0AF` |
| `C:\models\Caveling-2-Mini-NVFP4.gguf` | `18,233,040,256 B` (`16.970 GiB`) | `EE853CE261856BA163A3A7B57712FB6C0302065257ED4359FBE1856979126117` |
| `C:\models\dspark-Caveling-2-Mini-Q8_0.gguf` | `404,128,928 B` (`0.365 GiB`) | `A042EF0A944DA93159CA28A31537098A80421E26DFF6DE577598BEC08182EA87` |
| `C:\llama.cpp\llama-server.exe` (`b12917`) | — | `DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93` |

---

## 3. Cells (Strictly Serial — One GPU Job at a Time)

Shared flags every cell: `-ngl 99 -c 32768 -np 1 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080` plus loop-pinned `-ot 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU'`.

| Order | Cell Label | Model | `-ub` | Draft Flags | Purpose |
| --- | --- | --- | --- | --- | --- |
| 0 | **PRETEST-V2-DSPARK** | Old anchor `3666D88D` | `512` *(fallback `128` if peak > 11.5 GiB or OOM)* | `-md C:\models\dspark-Caveling-2-Mini-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 -ngld 99` | Live load + `/health` 200 + 1 tiny sanity completion (`max_tokens=16`) + clean stop. Confirms `b12917` loads `[5120, 768]` DSpark cleanly AND locks `-ub` (`512` vs `128`) for V2-2/V2-3. |
| 1 | **V2-1-anchor-b12917** | Old anchor `3666D88D` | `512` | none | Pure `b12615 -> b12917` re-baseline on shipped anchor (compare vs `14/20 @ 17.12 t/s`). |
| 2 | **V2-2-anchor-dspark2** | Old anchor `3666D88D` | *from PRETEST* (`512` or `128`) | `--spec-type draft-dspark --spec-draft-n-max 2 -ngld 99` | Primary DSpark speed + quality test on old Inkling anchor (`n-max 2`). *(Note: if PRETEST forced `-ub 128`, disclose `-ub` delta vs V2-1.)* |
| 3 | **V2-3-anchor-dspark4** | Old anchor `3666D88D` | *same as V2-2* | `--spec-type draft-dspark --spec-draft-n-max 4 -ngld 99` | Draft-depth sweep (`n-max 4`) on old Inkling anchor. |
| 4 | **V2-4-caveling-b12917** | Caveling NVFP4 `EE853CE2` | `128` | none | Pure `b12615 -> b12917` re-baseline on Caveling NVFP4 (compare vs `17/20 @ 13.77 t/s`). |
| 5 | **V2-5-caveling-dspark2** | Caveling NVFP4 `EE853CE2` | `128` | `--spec-type draft-dspark --spec-draft-n-max 2 -ngld 99` | Single-lever DSpark speed + quality lift on Caveling NVFP4 (`n-max 2`). |
| 6 | **V2-6-caveling-dspark4** | Caveling NVFP4 `EE853CE2` | `128` | `--spec-type draft-dspark --spec-draft-n-max 4 -ngld 99` | Draft-depth sweep (`n-max 4`) on Caveling NVFP4. |

Battery per cell (sealed SPEC003 gates runner verbatim):
```powershell
uv run python colab/run_spec003_gates.py --base-url http://127.0.0.1:8080 --label SPEC010-<cell> --max-tokens 2048 --timeout 180
```
- Gates JSON lands in `reports/spec003_gates_SPEC010-<cell>.json`.
- Also log DSpark acceptance stats from the server `.err.log` (draft tokens generated vs accepted, acceptance %, and effective wall-clock time per battery) in the morning brief!

---

## 4. Watch Conditions & Crash Protocol (Frozen — Unattended Overnight Watch Authorized by 6700XT)

Between **every** cell (after clean server stop, before next launch):
```powershell
Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddMinutes(-25)} -ErrorAction SilentlyContinue | Select-Object TimeCreated, Id, ProviderName
```

- **TRIP:** any `atieclxx` / `amdkmda` / `amd` provider fault (Event 1000/1001), any `6008` bugcheck, any WHEA display event, OR `llama-server` exits mid-battery with a non-empty `.err.log`.
- **On trip:** kill any `llama-server`, HALT THE QUEUE immediately, append `STATUS: ABORTED` + raw event lines to the Result log + `CREW_BOARD.md`, NO auto-retry, NO DDU.
- **DSpark carve-out:** if `PRETEST-V2-DSPARK` still fails to load the drafter cleanly on `b12917`, abort the DSpark cells (`V2-2, V2-3, V2-5, V2-6`) with the exact raw error, still run the two pure `b12917` engine re-baselines (`V2-1` and `V2-4`), and stop cleanly.

---

## 5. Hard Limits & Morning Deliverables

- OpenCode (GLM-5.3 parent; delegate to Haiku/Luna as he sees fit) runs the overnight queue strictly serial on the GPU.
- No README/FACTS/DIGEST writes, no `git push`, no Colab spend, no extra model downloads.
- When the last cell finishes (or on abort):
  1. Stop all `llama-server` processes cleanly (`GPU_LANE_CLEAR`) and run a final Event Log sweep.
  2. Append the structured results table + DSpark acceptance stats to this file's `Result log`, write `reports/SPEC010_V2_MORNING_BRIEF_2026-12-02.md`, and append a concise `## [OPENCODE @ ...]` summary to `specs/SPEC010-CAVELING-BENCH/CREW_BOARD.md` for 6700XT + AGY over coffee.

---

## Result log (append-only)

_(OpenCode appends observed preflight, pretest, and cell results below; no hand-typed numbers.)_

### [OPENCODE @ 2026-12-01 23:35] — FULL 6-CELL RUN COMPLETE (all `observed`)

**Preflight (§2):** SHA-256 re-verified 5/5 exact (anchor `3666D88D…677F0AF`, Caveling `EE853CE2…126117`, dspark `A042EF0A…82EA87`, `llama-server.exe` `DDCDAEF9…529BB93`, `ggml-vulkan.dll` `6C26D154…401508`); live `--version` = `1.1.0-dev b12917 b9073e548`; no `llama-server` running at watch start.

**PRETEST-V2-DSPARK: PASS.** Drafter loads cleanly (`has_markov_context=true`), `/health` 200 in ~5 s, 16-token sanity completion OK (100% draft accept, 39.06 t/s), **9.700 GiB dedicated at `-ub 512`** → `-ub 512` LOCKED for V2-2/V2-3 (no OOM, under the 11.5 gate). Clean stop, 0 Event Log faults.

| Cell | `-ub` | Score | Mean tok/s | Battery wall | Peak VRAM (GiB) | DSpark accept |
| --- | --- | --- | --- | --- | --- | --- |
| V2-1-anchor-b12917 | 512 | **11/20** (`01/04/06/09/14/15/18/19/20`) | 26.56 | 705.3 s | 8.357 | — |
| V2-2-anchor-dspark2 | 512 | **13/20** (`04/06/09/12/15/18/19`) | 32.23 | 602.4 s | 9.710 | 74.0% (11,669/15,777) |
| V2-3-anchor-dspark4 | 512 | **13/20** (`04/06/09/14/15/18/19`) | 28.53 | 594.5 s | 9.783 | 56.8% (11,120/19,568) |
| V2-4-caveling-b12917 | 128 | **17/20** (`06/09/18`) | 19.44 | 346.6 s | 9.518 | — |
| V2-5-caveling-dspark2 | 128 | **17/20** (`06/09/18`) | **23.11** | **291.1 s** | 10.387 | 60.2% (3,383/5,622) |
| V2-6-caveling-dspark4 | 128 | **17/20** (`06/09/18`) | 21.59 | 339.5 s | 10.461 | 44.3% (4,218/9,528) |

**Answers (spec §1):** (1) b12917 speed gain real (anchor +55%, Caveling +41%) but **anchor quality fell 14/20 → 11/20** (6 of 9 fails are 2048-cap `length` rambles — new b12917 behavior; Caveling unaffected, holds 17/20 exactly). (2) Anchor+DSpark: n-max 2 = 32.23 t/s @ 13/20, acceptance 74.0%; n-max 4 slower (28.53) at 56.8% — depth loses. (3) **Caveling+DSpark n-max 2 = night's winner: 17/20 @ 23.11 t/s, 291 s wall, 10.387 GiB — +3 gates and +34% decode vs the shipped b12615 anchor, NVFP4 tax mostly cured, zero quality cost.** Draft-depth verdict: `n-max 2` beats `n-max 4` on both models.

**Watch integrity:** strictly serial cells, clean server stop between every cell, §4 Event Log sweep after every cell — **13 sweeps, all 0 faults**, no mid-battery server exits. Watch window 22:19–23:34. GPU lane left clear (`GPU_LANE_CLEAR`, 0 servers, final sweep clean at 23:33:44). Deviations (no GPU battery time lost, stub logs on disk): one V2-1 launch aborted pre-start (bad empty-arg wrapper call), one V2-3 launch + one battery process killed by my own shell timeouts pre-battery, all relaunched clean — details in §6 of the morning brief.

**Raw:** `reports/spec003_gates_SPEC010-V2-{1..6}-*.json`, `reports/gates_console_SPEC010-V2-{1..6}-*.log`, `reports/serve_spec010_*_20261201_*.log`. **Morning brief:** `reports/SPEC010_V2_MORNING_BRIEF_2026-12-02.md`. No README edits, no commits — held for 6700XT review.
