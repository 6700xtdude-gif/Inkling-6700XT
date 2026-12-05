# SPEC015 — Context Ceiling Without Vision (`-c` growth sweep, text-only)

**spec_id:** SPEC015-CTX-CEILING · **version:** 1.0 · **created:** 2026-12-04 (frozen before GPU spend)
**status:** FROZEN — forecast targets recorded in §1; measured numbers may falsify them, that is the point.
**author:** GLM-5.3 (OpenCode, opencode-go), ordered by 6700XT ("how much ctx can we grow to fill that space when vision is absent... let's fins out", 2026-12-04)
**engine:** `C:\llama.cpp\llama-server.exe` b12917 (`DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93`, re-verify at preflight)
**seed:** `6700` · **temp:** `0.0` · **GPU cost:** ~30 min serial queue

---

## 1. Question & Forecast

SPEC014 priced vision at `+0.214 GiB`. The Architect asks the mirror question: without the projector, how far can `-c` grow before the `11.5 GiB` G1 line stops it?

- **Model cap (`documented`, GGUF header, dumped 2026-12-04 with a stdlib parser):** `inkling2_loop.context_length = 1048576` — the model is trained to 1M tokens. VRAM, not the model, is the binding constraint. `sliding_window = 1024` with a 5-of-6 SWA pattern: only the full-attention KV slice grows with `-c`.
- **Forecast (`inferred`, from the sealed LOOP_ANATOMY arithmetic + the observed V2-5 idle `10.387 GiB` at 32K):** KV(ctx) ~ `0.302 GiB x (ctx/32K) + 0.047 GiB` SWA at `q4_0` K+V.

| ctx | KV est. | idle dedicated forecast | expectation |
| --- | --- | --- | --- |
| 65,536 | 0.65 GiB | 10.70 GiB | PASS |
| 98,304 | 0.96 GiB | 11.00 GiB | PASS |
| 131,072 | 1.26 GiB | 11.31 GiB | PASS (marginal) |
| 163,840 | 1.56 GiB | 11.62 GiB | FAIL (falsification boundary) |

**H1:** the largest passing ctx is 131072 (128K). **H0:** 128K exceeds the line and the ceiling lands at 96K or below.

## 2. Frozen Build Record

| File | SHA-256 (verified this evening, SPEC014 preflight) |
| --- | --- |
| `C:\models\Caveling-2-Mini-NVFP4.gguf` | `EE853CE261856BA163A3A7B57712FB6C0302065257ED4359FBE1856979126117` -> re-verify |
| `C:\models\dspark-Caveling-2-Mini-Q8_0.gguf` | `A042EF0A944DA93159CA28A31537098A80421E26DFF6DE577598BEC08182EA87` -> re-verify |
| `C:\llama.cpp\llama-server.exe` | `DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93` -> re-verify |

**No `--mmproj` in any cell.** All other flags byte-identical to sealed V2-5 / SPEC014: `-ngl 99 -np 1 -ub 128 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja -ot "blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU" -md dspark --spec-type draft-dspark --spec-draft-n-max 2 -ngld 99`. **Single lever: `-c`.**

## 3. Cells (strictly serial, ascending, stop at first G1 fail)

VRAM probe: `scripts/measure_vram_spec015.py` — the house PID-scoped process-counter method lifted verbatim from `colab/run_spec003_gates.py` (the 2026-11-29 corrected method; the SPEC014 all-instance sampler failed and is not reused).

| Cell | `-c` | Content |
| --- | --- | --- |
| **PRE** (0 GPU) | — | Re-verify §2 hashes; GPU idle; event baseline; router down (Tier 1) |
| **S15-A-64K** | 65536 | load -> health 200 -> idle VRAM probe -> 256-tok decode timing -> clean stop |
| **S15-B-96K** | 98304 | same |
| **S15-C-128K** | 131072 | same |
| **S15-D-160K** | 163840 | same — run ONLY if C passed; expected to FAIL and define the boundary (a fail here is data, not a trip) |
| **S15-E-DEPTH** | winner's `-c` | refill to 65,536 tokens: prefill wall + tg timing at depth + VRAM growth during fill |
| **S15-F-COMPACT** *(v1.1 addendum, ordered by 6700XT mid-run 2026-12-04: "pi would auto compact at the desired time, but man does it take forever to come back for a new prompt... tack on a test at the end")* | 32768 (the config pi actually runs) | boot fresh; fill to ~24K (mid-session pi shape) via `scripts/compact_sim_spec015.py`; time three phases: cold fill, warm append (prefix-cache delta), compact sim (rewritten opening -> cache miss -> full cold re-prefill at depth). Quantifies the post-auto-compact stall and its prefill-at-depth driver. |
| **POSTFLIGHT** | — | stop server; `Start-ScheduledTask 'llama-router-9931'`; health 200 on `10.10.10.1:9931`; netstat PID proof |

## 4. Gates (frozen; deltas, no verdicts)

- **G1 (per sweep cell):** idle dedicated `<= 11.5 GiB` (absolute house line). A `>= 11.35 GiB` reading passes but is flagged MARGINAL (0.15 growth margin). First fail halts the ascending sweep.
- **G2 (winner, S15-E):** dedicated growth during the 64K-token fill `<= 0.15 GiB`; sustained tg at depth `>= 18.5 t/s` (anchor 23.11 x 0.8 — the frozen floor of "still daily-usable").
- **Informational (no bar):** prefill rate at depth (the practical pain of big ctx — cold fills cost minutes; disclosed in the menu answer), and per-cell idle decode timing.

## 5. Hard Limits

- No README/FACTS/DIGEST/memory writes from this run; commit spec + artifacts when the queue completes (pre-authorized by tonight's helm order).
- One GPU job at a time; clean stop between cells; absolute paths; event-log sweep between cells (TRIP protocol per SPEC010 §5; an S15-D G1 fail is an expected result, NOT a trip).
- No downloads, no engine changes, no rope scaling (one lever: `-c`; the model's 1M trained cap makes scaling moot at these sizes).

## Result Log (append-only)

_(entries appended below as cells complete; no hand-typed numbers)_

- 2026-12-04 PRE (GLM-5.3, `observed`): §2 hashes mechanically re-verified against the frozen rows (regex containment, all True); router (PID 9188, up since the SPEC014 postflight) stopped for the queue (Tier 1); port 8080 free; event baseline Level 1/2 (past hour) = 0.
- 2026-12-04 S15-A-64K (`observed`): health 200 at 9 s; idle `proc_ded=10.532`; 256-tok probe `20.16 t/s`; clean stop; sweep 0.
- 2026-12-04 S15-B-96K (`observed`): health 9 s; idle `10.588`; probe `20.00 t/s`; clean.
- 2026-12-04 S15-C-128K (`observed`): health 9 s; idle `10.529`; probe `17.86 t/s`; clean. Idle flat across A-C triggers the v1.1 deviation (see Deviations).
- 2026-12-04 S15-D-160K (`observed`): health 9 s; idle `10.513`; probe `17.05 t/s`; clean. Frozen matrix complete: all four cells PASS idle G1 trivially. Disclosed: the 256-tok idle probe itself declines with `-c` even at depth ~0 (`20.16 -> 17.05`, one small sample per cell).
- 2026-12-04 S15-E-DEPTH (160K ctx, `observed`): health 9 s; fill **57,223 tokens in 1,625.5 s** (**35.20 t/s** average prefill, degrading with depth); milestone sampler 368 rows (pre-boot `NA` rows present), peak `proc_ded=10.61`, mid-fill `10.608`; post-fill probe `10.61 / 11.097 / 11.072 / 11.158` (proc_ded / proc_shared / adapter_ded / adapter_shared); **tg at depth 16.88 t/s** (256 tok) -> frozen G2 floor (18.5) **FAILS**; dedicated growth `+0.10 GiB`, shared growth `+0.55 GiB` (below the 1.0 alarm; `-ot` DDR4 staging), adapter `10.975 -> 11.072`. VRAM never threatened the line at 57K depth.
- 2026-12-04 S15-F attempt 1 (`observed`, INVALID, kept as data): probe bug — all three phases measured a 16-token prompt (see Deviations). JSONs: `reports/spec015_f_phase*.json`.
- 2026-12-04 S15-F-COMPACT-REDO (32K ctx, `observed`): health 4 s; PHASE1 cold fill **23,423 tok / 320.8 s (73.01 t/s)**; PHASE2 warm append 23,438 tok / **6.2 s**; PHASE3 compact sim (rewritten opening, cache miss) 23,423 tok / **321.9 s (72.76 t/s)** -> the post-compact stall at pi's session shape is **~5.4 min vs 6.2 s warm (52x)**. Post VRAM `10.484 / 9.081 / 10.946 / 9.142`. Clean stop; sweep 0.
- 2026-12-04 POSTFLIGHT (`observed`): router restored via `Start-ScheduledTask 'llama-router-9931'`; health 200 at 6 s; netstat `10.10.10.1:9931 LISTENING PID 3176`; event sweep 0.
- 2026-12-04 GATE TALLY: **G1 PASS** (worst reading `11.072 GiB` adapter at 57K depth; flat-idle caveat per v1.1). **G2 FAIL** (`16.88 < 18.5` t/s at 57K depth in the 160K window). Compact stall quantified at `~5.4 min` per auto-compact at pi's shape. Full receipts: `reports/SPEC015_CTX_CEILING_RESULT_2026-12-04.md`.

## Deviations Log (append-only)

- 2026-12-04 (GLM-5.3, mid-run, **version 1.1**): cells A-C revealed idle-after-load dedicated VRAM is essentially FLAT across `-c` (64K `10.532`, 96K `10.588`, 128K `10.529` — a `0.06 GiB` band, all "passing" trivially). `inferred` cause: on WDDM/Vulkan the KV pages materialize only when written, so idle probes do not measure KV cost. The frozen idle G1 is therefore necessary but NOT sufficient, and the frozen S15-E growth bar (`<= 0.15 GiB` delta) was written under a pre-allocation assumption that is false on this host — a healthy fill WILL show page-materialization growth. **v1.1 corrections (gate intent unchanged: fit within `11.5 GiB` at depth):** (1) the residency verdict is `(idle + fill growth) <= 11.5 GiB` measured by milestone VRAM samples during the S15-E fill; (2) S15-E samples the house PID-scoped probe every ~8 s during the fill; (3) the deliverable adds the measured KV slope and a projected ceiling (projection labeled `inferred`). The S15-D-160K cell still runs to complete the frozen matrix.
- 2026-12-04 (GLM-5.3, mid-run mechanics deviation): `compact_sim_spec015.py` attempt 1 passed a content STRING where `post()` indexed `messages[0]` — yielding a single-character prompt (16 tokens with template) for all three phases; the timing data is invalid but kept as data (`reports/spec015_f_phase*.json`). `post()` fixed to take the content directly; cell rerun the same evening as `S15-F-COMPACT-REDO`. Logged before the rerun.
