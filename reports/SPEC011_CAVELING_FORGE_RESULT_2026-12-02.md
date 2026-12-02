# SPEC011 — Hammer-Forged Caveling Serve Result (2026-12-02)

**For:** 6700XT (verdict held for you) · **From:** OpenCode (GPU lane, strictly serial, no delegation)
**Spec:** `specs/SPEC011-CAVELING-FORGE/TEST_SPEC.md` (frozen v1.0, unmodified) · **Engine:** `b12917` (`b9073e548`)
**Status:** PRETEST-S11 PASS + S11-1..S11-3 complete + conditional S11-4 fired (S11-3 score ≠ S11-2). Zero Event Log faults at every sweep. GPU lane left clear. No README edits, no commits.

---

## 1. Verdict up front

**H0 stands — V2-5 (`Caveling-2-Mini-NVFP4` + DSpark `n-max 2`) remains the champion at `17/20 @ 23.11 t/s`.**

The forge delivered the **speed** it promised — both exports beat V2-5 decisively (**31.0–31.2 t/s**, the predicted 28–33 range, at just **9.1–9.7 GiB**) — but **neither export holds Caveling's 17/20**. Best forge cell is **S11-3 (Q8Attn + DSpark): `15/20 @ 31.01 t/s`**. The QAD heal (outer Q2 loss −54.5%) wasn't enough: the quality Caveling bought over the old anchor lives in its **NVFP4 outer experts**, and swapping them for Q2_G32 gives back 2–5 gates.

**Second surprise (observed):** the **Q8_0-attention control beat the lossless BF16 export** in both configs (15 vs 13 with DSpark, 13 vs 12 without). "Lossless attention" did not help this gate set.

## 2. Results matrix (all `observed`, seed 6700, temp 0, 32K `q4_0` KV, `-fa 1`, loop-pinned `-ot`, `-ub 128`, `--jinja`, b12917)

| Cell | Model | DSpark | Score | Mean tok/s | Battery wall | Peak VRAM | Accept (token-weighted) | Fail set |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PRETEST-S11 | BF16Attn | n-max 2 | — (load + `/health` 200 + 16-tok sanity, 10/10 draft accept) | 36.50 (sanity) | — | 9.670 GiB | — | — |
| S11-1 | BF16Attn | none | **12/20** | 24.33 | 639.1 s | 8.806 GiB | — | `01/04/06/09/15/16/18/19` |
| S11-2 | BF16Attn | n-max 2 | **13/20** | **31.21** | 379.5 s | 9.678 GiB | **79.1%** (7,428/9,388) | `01/06/09/10/12/15/18` |
| S11-3 | Q8Attn | n-max 2 | **15/20** | **31.01** | **289.4 s** | 9.111 GiB | **70.7%** (5,241/7,408) | `04/06/09/18/19` |
| S11-4 *(conditional)* | Q8Attn | none | **13/20** | 26.48 | 472.6 s | 8.241 GiB | — | `01/06/09/12/15/18/19` |

Reference bars from SPEC010 v2: **V2-4** (NVFP4 nodraft) `17/20 @ 19.44 t/s`, `9.52 GiB` · **V2-5** (NVFP4 + dspark2) `17/20 @ 23.11 t/s`, `291.1 s`, `10.39 GiB`, `60.2%` accept.

G1 residency passed all four cells (peak ≤ 9.678 GiB vs 11.5 gate; growth ≤ 0.009 GiB). G3 (35 t/s) formally failed everywhere as before.

## 3. What the four cells isolate

- **Layout speed gain (CONFIRMED):** S11-1 vs V2-4 — same model, same flags, only `NVFP4 → Q4G32/Q2G32` changed: **19.44 → 24.33 t/s (+25%) nodraft**. With DSpark the gap widens: accept jumps **60.2% → 79.1%** (the drafter predicts the quantized target far better than NVFP4), giving **31.2 t/s (+35% over V2-5)**.
- **Outer-expert quality cost (CONFIRMED):** the same swap costs **5 gates nodraft (17→12)** and **2–4 gates with DSpark (17→13/15)**. NVFP4's outer experts are carrying the loop-cure; QAD-healed Q2_G32 doesn't recover it. The S11 fail sets are full of `finish_reason=length` rambles — the forged builds lose Caveling's clean termination, exactly the disease the old anchor caught on b12917.
- **Attention precision (REVERSAL — observed, cause `hypothesis`):** Q8Attn > BF16Attn in both configs (+1 nodraft, +2 with DSpark). Lossless attention did not pay; plausible explanations (Q8 noise as regularizer / BF16-tuned projections interacting differently with FA path) are untested hypotheses.
- **DSpark is not content-neutral (observed):** it moved fail sets on both exports, net **+1/+2 gates** — a mild quality stabilizer on the forge builds, not just a speed lever.
- **Persistent fails:** `06/09/18` fail in every S11 cell — `06/09` are Caveling's own misses (NVFP4 also fails them), `18` (`0x1002`/`0x73DF`) remains uncured by anything tried to date.

## 4. Preflight & watch integrity (spec §4, all `observed`)

- SHA-256 re-verified **5/5 exact** before any GPU time: BF16Attn `71E319B5…55E1E`, Q8Attn `5CD30CA9…BD4F1D`, dspark `A042EF0A…82EA87`, `llama-server.exe` `DDCDAEF9…529BB93`, `ggml-vulkan.dll` `6C26D154…401508`. Live engine `--version` = `1.1.0-dev b12917 b9073e548`. GPU lane clear at start.
- PRETEST-S11 PASS: drafter loads clean (`has_markov_context=true`), sanity 16 tok @ 36.50 t/s (10/10 accept), **9.67 GiB at `-ub 128`** — under gate, `-ub 128` locked per spec (no PRETEST lever decision needed this time).
- Watch window 14:09–14:47. Strictly serial; clean server stop between every cell; Event Log sweep after every cell — **all 0 faults**. No mid-battery server exits; no ops deviations today.
- **Disclosure:** serve logs carry the `serve_spec010_*` filename prefix — the sealed parameterized launcher (`scripts/serve_spec010.ps1`) was reused verbatim because its flag set is byte-identical to SPEC011's shared flags; cell names (`PRETEST-S11`, `S11-1..4`) keep the logs unambiguous. No new scripts written.

## 5. Held for 6700XT's verdict (no action taken)

1. **Champion unchanged:** V2-5 stays the daily driver (`17/20 @ 23.11 t/s`). The forge lane's 11.22 CU bought a confirmed speed ceiling, not a crown.
2. **The forge builds are still useful:** S11-3 (`Q8Attn + dspark2`) is the fastest 15-gate-class config on the rig — a legit speed pick for tasks that tolerate 15/20. S11-2/3 also proved the drafter hits **79% acceptance** on Q4G32/Q2G32 targets.
3. **Next-lever options (design calls, not run):** (a) accept H0 and park the forge lane; (b) re-forge with **higher-precision outer experts** (Q3/Q4 instead of Q2_G32) — outer runs on DDR4 via `-ot`, so it costs RAM (64 GB available) and some CPU-loop speed, not VRAM; (c) investigate the BF16-attention reversal before any future "lossless" export.
4. Per standing order: **no README edits, no `git push`** — raw JSONs, console logs, serve logs, this report, the spec Result log, and the CREW_BOARD block are on disk for review.

## 6. Raw artifact index (no hand-typed numbers)

- Gates JSONs: `reports/spec003_gates_SPEC011-S11-{1..4}-*.json` (4 files, sealed runner)
- Console logs: `reports/gates_console_SPEC011-S11-{1..4}-*.log`
- Serve logs: `reports/serve_spec010_{PRETEST-S11,S11-1..S11-4}_20261202_*.out.log` / `.err.log`
- Acceptance: token-weighted sums of `draft acceptance` lines per dspark cell's `.err.log` (same regex as SPEC010 v2)

*~600 words | ~3 min read*
