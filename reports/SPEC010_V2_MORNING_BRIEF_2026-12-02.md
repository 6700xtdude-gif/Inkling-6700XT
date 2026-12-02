# SPEC010 v2 — Overnight Morning Brief (b12917 + DSpark matrix)

**For:** 6700XT (coffee) · **From:** OpenCode night watch (GLM-5.3 parent, no delegation — serial GPU lane kept in one hand)
**Date:** 2026-12-02 · **Spec:** `specs/SPEC010-CAVELING-BENCH/TEST_SPEC_V2.md` (frozen v2.0, unmodified)
**Status:** ALL 6 CELLS COMPLETE + PRETEST PASS. Zero Event Log faults at every sweep (13 sweeps incl. baseline + final, all 0). GPU lane left clear (`GPU_LANE_CLEAR`, 0 servers). No README edits, no commits — everything on disk.

---

## 1. Headline (plain takeaway first)

**The night's winner is V2-5 — Caveling-NVFP4 + DSpark `n-max 2`: `17/20 @ 23.11 t/s` in `10.387 GiB`.**

Against the shipped b12615 anchor (`14/20 @ 17.12–17.22 t/s`), that is **+3 gate passes AND +34% decode speed** in one config. Caveling's NVFP4 speed tax is mostly cured by DSpark (19.44 → 23.11 t/s) with **zero quality cost** — the fail set stayed exactly `06/09/18` across all three Caveling cells.

The surprise: the **old anchor got slower-brained on b12917**. Pure-engine re-baseline (V2-1) dropped it `14/20 → 11/20`, with 6 of 9 fails being `finish_reason=length` rambles to the 2048 cap. b12917 is +55% faster on the anchor (26.56 t/s) but it doesn't stop talking. DSpark partially rescued it (11 → 13), still short of its b12615 score. Caveling shows **none** of this rambling — clean `stop` terminations all night.

## 2. Results matrix (all `observed`, seed 6700, temp 0, 32K q4_0 KV, `-fa 1`, loop-pinned `-ot`, `--jinja`)

| Cell | Config | `-ub` | Score | Mean tok/s | Battery wall | Peak VRAM | DSpark accept |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PRETEST-V2-DSPARK | anchor + dspark2 load probe | 512 | — (load + `/health` 200 + 16-tok sanity OK) | 39.06 (sanity) | — | **9.700 GiB** | 10/10 (sanity) |
| V2-1 | anchor, no draft | 512 | **11/20** ❗ | **26.56** | 705.3 s | 8.357 GiB | — |
| V2-2 | anchor + dspark `n-max 2` | 512 | **13/20** | **32.23** | 602.4 s | 9.710 GiB | **74.0%** (11,669/15,777) |
| V2-3 | anchor + dspark `n-max 4` | 512 | **13/20** | 28.53 | 594.5 s | 9.783 GiB | **56.8%** (11,120/19,568) |
| V2-4 | Caveling NVFP4, no draft | 128 | **17/20** | **19.44** | 346.6 s | 9.518 GiB | — |
| V2-5 | Caveling + dspark `n-max 2` | 128 | **17/20** | **23.11** | **291.1 s** | 10.387 GiB | **60.2%** (3,383/5,622) |
| V2-6 | Caveling + dspark `n-max 4` | 128 | **17/20** | 21.59 | 339.5 s | 10.461 GiB | **44.3%** (4,218/9,528) |

Failure sets (`observed` from gates JSONs):
- V2-1: `01/04/06/09/14/15/18/19/20` — anchor's b12615 set was `04/06/09/15/18/19`; **new casualties `01`, `14`, `20`**.
- V2-2: `04/06/09/12/15/18/19` (G2-01/14/20 recovered vs V2-1; G2-12 slipped).
- V2-3: `04/06/09/14/15/18/19` (G2-12 recovered; G2-14 slipped).
- V2-4 / V2-5 / V2-6: all **identical** `06/09/18` — same as b12615 C1 (`04` and `19` stayed cured, `18` still fails: missing `0x1002`/`0x73DF`).

G1 residency passed every cell (peak ≤ 10.461 GiB vs 11.5 gate; dedicated growth ≤ 0.077 GiB). G3 (35 t/s target) formally failed everywhere as before — the 2.4B-class reality on this rig.

## 3. Answers to the spec's three questions

1. **Pure engine gain (b12615 → b12917):** Speed yes, quality mixed. Anchor +55% (17.2 → 26.56 t/s) but **score fell 14/20 → 11/20**; Caveling +41% (13.77 → 19.44 t/s) and **held 17/20 exactly**. → The anchor's b12917 baseline does NOT hold its b12615 score; Caveling does. (`observed`)
2. **Anchor + DSpark:** Real speedup, partial quality rescue. `n-max 2`: **32.23 t/s** (2.1× the old sealed 17.12; +21% over b12917 nodraft) and 11 → **13/20**. Acceptance 74.0%. `n-max 4` is a net loss: 28.53 t/s at 56.8% acceptance. → DSpark does not restore the anchor's b12615 14/20. (`observed`)
3. **Caveling + DSpark:** **Yes — the NVFP4 tax is mostly recovered and quality is untouched.** `n-max 2`: 13.77 (b12615) → 19.44 (b12917 nodraft) → **23.11 t/s**, holding `17/20`. `n-max 4` loses again (21.59 t/s, 44.3%). Best battery wall of the night: 291 s. (`observed`)

**Draft-depth verdict:** `n-max 2` beats `n-max 4` on both models. Deep drafts cost more than they earn: acceptance drops 74→57% (anchor) and 60→44% (Caveling). (`observed`)

## 4. DSpark acceptance stats (per spec §3 — from serve `.err.log` `print_timing` lines, token-weighted)

- V2-2 (anchor, n-max 2): 11,669 accepted / 15,777 generated = **74.0%** across 20 requests.
- V2-3 (anchor, n-max 4): 11,120 / 19,568 = **56.8%**.
- V2-5 (caveling, n-max 2): 3,383 / 5,622 = **60.2%** (fewer tokens generated overall — Caveling terminates cleanly).
- V2-6 (caveling, n-max 4): 4,218 / 9,528 = **44.3%**.
- Bonus: the chat API's `timings` block now exposes `draft_n` / `draft_n_accepted` per request, and the serve log prints per-request acceptance lines — both new on b12917. (`observed`)

## 5. Preflight evidence (per spec §2, before any GPU time)

SHA-256 re-verified 5/5 exact (`observed`): anchor `3666D88D…677F0AF`, Caveling `EE853CE2…126117`, dspark `A042EF0A…82EA87`, `llama-server.exe` `DDCDAEF9…529BB93`, `ggml-vulkan.dll` `6C26D154…401508`. `llama-server.exe --version` → `1.1.0-dev b12917 b9073e548` live. No `llama-server` processes running at watch start.

- **PRETEST-V2-DSPARK PASS:** drafter loads cleanly on both models (`has_markov_context=true` — the C2 `joint_proj [5120,768]` blocker is gone on b12917), `/health` 200 in ~5 s (warm page cache), sanity completion OK (16 tok, 100% draft accept), **9.700 GiB dedicated at `-ub 512`** → **`-ub 512` locked for V2-2/V2-3** (no OOM, under gate). V2-1 also ran at 512 per spec, so all three anchor cells are `-ub`-consistent. *Disclosure:* AGY's 22:15 smoke used `-ub 128` for the dspark cells — the small tok/s delta vs tonight's numbers is partly that lever.
- Known-benign load warnings re-confirmed: the `ctx_other` memory-fit probe line and `special_eos_id` tokenizer warning (never bit).

## 6. Ops log & deviations (append-only honesty)

- Watch window 22:19–23:34 local. Cells strictly serial; server stopped clean between every cell; §4 Event Log sweep after every cell — **all 0 faults** (`atieclxx`/`amdkmda`/WHEA/6008: none). No mid-battery server exits; no `.err.log` crashes.
- **Deviation 1 (no GPU time lost):** first V2-1 launch aborted pre-start — my wrapper invocation passed `-DraftModel ''`, which `powershell -File` drops, and the sealed script (correctly) rejected the missing-argument call. No server had started; relaunched correctly.
- **Deviation 2 (no battery time lost):** first V2-3 server launch attached a 60 s shell timeout and was stopped at load-complete, pre-battery; relaunched clean. Stub logs remain at `serve_spec010_V2-3-anchor-dspark4_20261201_225820.*` (zero requests served). Also an early battery-process attempt was killed by a 30 s timeout before sending any prompt. Zero GPU battery time spent on either.
- **Note (benign, flagged so it doesn't trip anyone):** `C:\llama.cpp` binaries carry future-dated timestamps (`12/2/2026 03:42`); this is the zip-extraction artifact from the upgrade, not a rebuild — both spec-frozen hashes match AGY's 22:04 record exactly. (`observed` + `inferred` cause)

## 7. Held for morning review (no action taken)

- **Anchor rambling regression:** V2-1 shows 6/9 fails ending at the 2048-token cap — behavior b12615 did not have. One plausible lever is b12917's new reasoning-preserve default (serve log: "chat template supports preserving reasoning, it is enabled by default… disable via `--no-reasoning-preserve`"). **`hypothesis` — untested; a one-cell falsification test (`--no-reasoning-preserve` on V2-1's config) would settle it, but the frozen spec doesn't include that flag, so it was not run.**
- **Design call, coffee decision:** production config candidate is **V2-5 (Caveling + DSpark n-max 2, `-ub 128`, 10.387 GiB)** — best quality+speed+wall combo. Anchor+DSpark (32.23 t/s) is the speed pick but sits at 13/20. `SPEC011` forge (BF16-attn Caveling rebuild) is still staged on Drive and now has a sharper target: beat 23.11 t/s while holding 17/20.
- Per the standing order: **no README edits, no `git push`, no FACTS/DIGEST writes** — all raw artifacts on disk for review.

## 8. Raw artifact index (no hand-typed numbers)

- Gates JSONs: `reports/spec003_gates_SPEC010-V2-{1..6}-*.json` (6 files, saved by the sealed runner)
- Console logs: `reports/gates_console_SPEC010-V2-{1..6}-*.log`
- Serve logs: `reports/serve_spec010_{PRETEST-V2-DSPARK,V2-1..V2-6}_20261201_*.out.log` / `.err.log` (+ 2 documented stub logs from Deviation 2)
- Acceptance stats: token-weighted sums of `draft acceptance` lines in each dspark cell's `.err.log` (command: `Select-String 'draft acceptance'` + regex sum, reproduced in §4)

*~650 words | ~3 min read*
