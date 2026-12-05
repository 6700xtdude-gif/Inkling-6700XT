# SPEC014 — Caveling-2-Mini Vision (mmproj Q8_0) Result — 2026-12-04

**spec_id:** SPEC014-CAVELING-VISION · **run:** 2026-12-04 evening queue, GLM-5.3 at the helm (authorized: "seal and test, teh helm is yours")
**engine:** `C:\llama.cpp\llama-server.exe` b12917 (`DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93`, re-verified at preflight)
**model:** `Caveling-2-Mini-NVFP4.gguf` (`EE853CE2...26117`) + `dspark-Caveling-2-Mini-Q8_0.gguf` (`A042EF0A...EA87`) + `mmproj-Caveling-2-Mini-Q8_0.gguf` (`FF510827...D3F9F`, 345,911,360 B, downloaded + verified this run)
**single lever vs sealed V2-5:** `--mmproj` mount. All other flags byte-identical (32K `q4_0` KV, loop-pinned `-ot`, `-ub 128`, `-lm none`, `-fa 1`, DSpark `n-max 2`, seed 6700, temp 0).

## Gate Tally

| Gate | Frozen bar | Measured | Verdict |
| :--- | :--- | :--- | :--- |
| **G1 residency** | peak dedicated `<= 11.5 GiB`, growth `<= 0.15 GiB` | **`10.601 GiB`** peak (battery window, grader process counters), growth **`0.0`**, shared growth `0.061` (alarm bar 1.0) | **PASS** — `+0.214 GiB` vs V2-5's sealed `10.387`, ~0.9 GiB under the line (forecast was `+0.322`; `inferred` vs `observed`, the projector weighs light in practice) |
| **G2 card utility** | `>= 3/5` frozen elements | **`5/5`** — red square, blue circle, green triangle, yellow star, exact text `SPEC014 6700` | **PASS** |
| **G3 wallpaper utility** | `>= 3/4` frozen details | **`4/4`** — red dual-fan GPU w/ black blades + silver bracket, `6700 XT` quoted, `RDNA 2` quoted, cyan-left/magenta-right circuit tree; declined to quote two unreadable labels (no hallucination) | **PASS** |
| **G4 no text regression** | `>= 16/20`, decode `20.8-25.4 t/s`, loops `<= 2/20` | **`17/20`** with the **identical failure set** to sealed V2-5 (`G2-06`, `G2-09`, `G2-18`); mean decode **`22.44 t/s`** (V2-5: 23.11, `-2.9%`); loops **`0/20`** (`fr=length` count 0); DSpark acceptance **`59.5%`** (4520/7594, V2-5: 60.2%) | **PASS** |

**H0 rejected — all four gates green.** The Q8_0 projector fits the 12 GB card at 32K with the full daily-driver flag set, sees real images correctly, and costs the text path nothing measurable. First live mmproj serve on this rig (`hypothesis` -> `observed`).

## Key Receipts

- Battery per-prompt: `reports/spec003_gates_SPEC014-B1-battery.json` (runner exit 0; grader's internal `G2 pass:false` at 17/20 and its `35 t/s` line are SPEC003 aspirational bars — informational only, per SPEC010 precedent).
- Grader VRAM method (house standard): `idle proc_ded=10.601 proc_shared=9.535; peak_dedicated_gib=10.601, growth 0.0`.
- Serve logs: `reports/serve_spec014_PRETEST-S14.{out,err}.log`, `reports/serve_spec014_V1-card.{out,err}.log` (V1/V2/B1 shared the V1-card server per spec).
- Vision replies (raw JSON): `reports/spec014_v1_card_reply.json`, `reports/spec014_v2_wallpaper_reply.json`.
- DSpark: token-weighted `59.5%` summed from all `print_timing` lines in the V1-card `.err.log`.

## Disclosures & Tooling Misses (failure is data)

1. **Standalone VRAM CSV sampler failed.** `reports/spec014_vram_queue.csv` (708 samples) recorded zeros — the `Get-Counter` path match never fired on this host. Kept as data; G1 evidence carried by the sealed grader's process counters instead. The encode-window (V1/V2) standalone peak was therefore not captured; the post-encode battery idle of `10.601 GiB` with `0.0` growth bounds it (`inferred`: encode peak `<= ~10.7 GiB`).
2. **V2 attempt 1 emptied its answer budget:** `finish_reason=length`, 512/512 tokens spent on reasoning, 0 visible content — reasoning trail shows correct perception. Probe patched for an optional `max_tokens` (deviation logged before rerun); attempt 2 with `2048` produced the full description. Lesson: reasoning-heavy vision prompts need `max_tokens >= 2048`.
3. **PRETEST sanity reply text was empty** at `max_tokens=16` (all 16 tokens were reasoning; `completion_tokens=16` proves generation). Caveling reasoning-first artifact, not a load fault.
4. **Router was already down at preflight** (PID 4784, up since 18:21, gone before teardown — not stopped by this run). Postflight restore verified: `10.10.10.1:9931 LISTENING PID 9188`, health 200 in 10 s.
5. Tier B ground truth was supplied by a cloud vision model (Grok 4.7 subagent, machine-reported), not a human; Caveling's reply independently agreed with it on all four frozen details.
6. Wall clock: ~30 min end to end (queue start to router restore; sampler last row `19:07:54` local). Event log Level 1/2: 0 across all sweeps. `B2-bf16` contingency not triggered.

## Environment Disclosure (added 2026-12-04 post-run, Pan Pan Pan)

The Architect reported (2026-12-04 evening) a BIOS change on 2026-12-02/03 that was unlogged at run time: **ReBAR corrected to fully enabled (was partial), PXE enabled, HDMI display left on the GPU.** This run (2026-12-04) is post-change; the sealed V2-5 anchor (2026-12-01/02) is pre-change. The G4 comparison (`17/20` same failure IDs, `22.44` vs `23.11 t/s`, `10.601` vs `10.387 GiB`) therefore **crosses an environment boundary** — the identical failure set supports the quality no-regression read, but single-digit-percent speed and VRAM deltas carry this caveat and are not attributable to the mmproj lever alone. Full record: endo `MEMORY/FACTS.jsonl` fact `hardware.bios_env_change_rebar_pxe_hdmi_20261202_03`. Tonight's numbers stand as the first clean post-change baseline.

## Deltas, No Verdict (6700XT judges)

- `10.387 -> 10.601 GiB` (+0.214, VRAM cost of eyes)
- `17/20 -> 17/20` (same failure IDs)
- `23.11 -> 22.44 t/s` (-2.9%)
- `60.2% -> 59.5%` DSpark acceptance
- `0/20 -> 0/20` thinking loops

Open question for the Architect: does `--mmproj` join the daily-driver router preset and the README's story, or stay a tested-but-dormant capability? Held per §6 until his call.
