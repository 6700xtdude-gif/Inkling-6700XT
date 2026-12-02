# SPEC012 — Caveling Q4_K_M Shootout Result (2026-12-02)

**For:** 6700XT (verdict held for you) · **From:** OpenCode (GPU lane, strictly serial)
**Spec:** `specs/SPEC012-CAVELING-Q4KM/TEST_SPEC.md` (frozen v1.0, unmodified) · **Engine:** `b12917` (`b9073e548`)
**Status:** PRETEST-S12 PASS + S12-1 + S12-2 complete. Zero Event Log faults at every sweep. GPU lane left clear. No README edits, no commits.

---

## 1. Verdict up front

**H0 stands — but Q4_K_M came the closest of anything today.** `S12-2` (`Q4_K_M` + DSpark `n-max 2`) delivers **`16/20 @ 25.08 t/s`** in `292.2 s` wall at `11.075 GiB`: it **beats V2-5's speed** (+8.5% over 23.11) and holds VRAM under the gate — but drops **one gate** below V2-5's `17/20`. So:

- **Quality Champion unchanged:** V2-5 (`Caveling-NVFP4` + dspark2) = `17/20 @ 23.11 t/s`.
- **Speed Pick unchanged:** S11-3 (forged Q8Attn + dspark2) = `15/20 @ 31.01 t/s`.
- **Q4_K_M + DSpark is the new middleweight:** the best *zero-CU, zero-forge* balance (`16/20` at `25.08 t/s`), one marginal gate away from taking both belts.

The single gate that moved: S12-1 fails `G2-13`, S12-2 fails `G2-12` (both `16/20`, different sets — the DSpark content-shuffle seen all day). Caveling's persistent `06/09/18` fail in every config.

## 2. Results (all `observed`, seed 6700, temp 0, 32K `q4_0` KV, `-fa 1`, loop-pinned `-ot`, `-ub 128`, `--jinja`, b12917)

| Cell | DSpark | Score | Mean tok/s | Battery wall | Peak VRAM | Accept (token-weighted) | Fail set |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PRETEST-S12 | n-max 2 | — (load + `/health` 200 + 16-tok sanity, 10/10 accept) | 23.37 (sanity) | — | **11.068 GiB** | — | — |
| S12-1-q4km-nodraft | none | **16/20** | 20.79 | 319.2 s | 10.204 GiB | — | `06/09/13/18` |
| S12-2-q4km-dspark2 | n-max 2 | **16/20** | **25.08** | **292.2 s** | 11.075 GiB | **58.9%** (3,660/6,216) | `06/09/12/18` |

Bars from the spec: V2-5 = `17/20 @ 23.11 t/s`, `291.1 s`, `10.387 GiB`, `60.2%` accept · S11-3 = `15/20 @ 31.01 t/s`, `9.111 GiB`, `70.7%`.
G1 residency passed both cells (peak ≤ 11.075 vs 11.5 gate; growth ≤ 0.009 GiB). G3 (35 t/s) formally failed as before.

## 3. What the shootout settles

- **Outer-expert precision is the quality lever — confirmed a third time.** Same model, same flags: NVFP4 outer = `17/20`; K-quant outer (`Q4_K/Q5_0`) = `16/20`; QAD-healed Q2 outer = `12–15/20`. The loop-cure Caveling bought is dose-dependent on outer-expert precision, and `Q4_K_M` recovers almost all of it without any Colab spend.
- **The NVFP4 Vulkan tax is real but small here:** Q4_K_M nodraft decodes `20.79` vs NVFP4's `19.44` (+7%) — nowhere near the forge's +25% (`Q4_0` block math is still the RDNA 2 speed king), but Q4_K_M also doesn't pay the forge's 2–5-gate quality bill.
- **DSpark lifts Q4_K_M by +20.6%** (20.79 → 25.08) at `58.9%` accept — nearly identical to its NVFP4 behavior (60.2%, +18.9%). The drafter is indifferent between the two Caveling targets; it loves only the forge builds (79.1%).
- **VRAM note (tight, but clean):** `11.075 GiB` peak is the highest of the whole series — `0.43 GiB` under the WDDM-safety gate, growth `0.009 GiB`, no spill alarms. Fine for a benchmark, tight for a daily driver that shares the desktop.

## 4. Preflight & watch integrity (all `observed`)

- SHA-256 re-verified **3/3 exact** before any GPU time: Q4_K_M `AAB63D16…87CD254` (size `18,398,579,616 B` exact), dspark `A042EF0A…82EA87`, `llama-server.exe` `DDCDAEF9…529BB93`. Lane clear at start; baseline sweep 0.
- PRETEST-S12 PASS at `-ub 128` (`11.068 GiB` → contingency `-ub 96` not needed); drafter loads clean (`has_markov_context=true`); clean stop.
- Watch window `15:03–15:17`. Strictly serial; clean stop between cells; Event Log sweep after every cell — **all 0 faults**; no mid-battery exits; **zero ops deviations**.
- Disclosure: serve logs carry the `serve_spec010_` filename prefix (sealed parameterized launcher reused verbatim — flag set byte-identical to SPEC012's shared flags; no new scripts written).

## 5. Held for 6700XT's verdict (no action taken)

1. **Belts unchanged:** V2-5 Quality Champion, S11-3 Speed Pick — but **Q4_K_M + DSpark (16/20 @ 25.08) is now the best zero-effort daily-driver candidate**: stock GGUF, no forge, +2 gates over the shipped anchor's original 14/20, 25 t/s, fits VRAM.
2. **If you want the 17th gate back at Q4_K_M speed:** the marginal fails are `G2-12/13` (```diff``` markers) — a `Q4_K_S`-outer or mixed K-quant outer re-forge is the obvious next single lever (`inferred` — untested).
3. Per standing order: **no README edits, no `git push`** — raw JSONs, console logs, serve logs, this report, the spec Result log, and the CREW_BOARD block are on disk for review.

## 6. Raw artifact index (no hand-typed numbers)

- Gates JSONs: `reports/spec003_gates_SPEC012-S12-{1,2}-*.json`
- Console logs: `reports/gates_console_SPEC012-S12-*.log`
- Serve logs: `reports/serve_spec010_{PRETEST-S12,S12-1,S12-2}_20261202_*.out.log` / `.err.log`
- Acceptance: token-weighted sum of `draft acceptance` lines in S12-2's `.err.log` (same regex as SPEC010/SPEC011)

*~550 words | ~2.5 min read*
