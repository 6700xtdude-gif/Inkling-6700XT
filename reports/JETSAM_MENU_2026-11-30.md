# Jetsam Menu - SPEC004 Measured (2026-11-30)

**Spec:** `specs/SPEC004-JETSAM-LEVER-GATE/TEST_SPEC.md` (frozen, committed `6511a67`, SHA-256 `b7dbf6af...`)
**Runner:** claude-haiku-5-5 subagent (OpenCode Go) under GLM-5.3 parent, released by 6700XT
**Engine:** llama-server b12615 (`a818a46f3`, SHA-256 `4d328c98...`) · **Model:** Q4G32/Q2G32 (`3666d88d...`, 11.11 GiB) · **Seed:** 6700 everywhere
**Method:** 30,017-token fill per cell, per-process VRAM attribution every 2 s (`scripts/g1_residency_probe.py`), detached server launches, one lever at a time.
**G1 wording (6700XT ruling):** spill = incremental shared growth during the fill, limit 0.15 GiB. Absolute shared recorded, never gated while `-ot` host buffers exist.

---

## The menu, ranked (all `observed` unless noted)

| Rank | Lever | VRAM freed | Measured cost | Status |
| --- | --- | --- | --- | --- |
| 1 | `-ub 512 -> 128` | **2.499 GiB** process peak (11.366 sealed night run -> 8.867) | prefill -16.2% (79.22 -> 66.32 t/s), decode -0.85 (16.35 -> 15.50) | tested, PASS |
| 2 | `-ub 128 -> 96` | **204.8 MiB** (93% of the 220 predicted) | prefill -8.1% more (66.32 -> 60.96), decode -0.33 | tested, PASS |
| 3 | `--fit-target 256` | **0 MiB here** - fitter held 2,509 MiB free, "no changes needed" | none | tested, INERT with slack. `inferred`: a tight-fit lever that may bite only when VRAM is scarce - keep it in the drawer for the next bigger model |
| 4 | `-b 1024` | 0 MiB | none | tested, dead |
| 5 | `-c 24576` | unmeasured - **spec gap**: the frozen 30K fill cannot fit a 24,576 context (HTTP 400) | would cost 8K of context | ABORTED; ~86 MiB not worth a v2 cell |
| 6 | Windows desktop floor (over RDP, Copilot/Dropbox/Edge open) | 249.6-266.9 MiB total | free to close; ~100 MiB of it is apps | observed, small; runner correctly refused to close 6700XT's live windows |
| 7 | L5 outer-1-bit re-forge | 2.1 GiB smaller file, fits fully (see below) | **quality: DEAD** | ruled DEAD by 6700XT 2026-11-30 |

**Zero spill in every cell:** shared growth +0.047 GiB across all six measured cells. The G1 envelope is real, measured, and generous - a model process that fits under ~11.5 GiB dedicated at 32K with q4_0 KV does not touch system RAM. The 2026-11-30 claim that "any size model spills into shared memory" is falsified on this card.

## The L5 story (one rung, three findings)

`Inkling-2-Mini-Jetsam-L5-outer1bit.gguf` (8.988 GiB, SHA-256 `fa57b198...`, first recorded 2026-11-30), launched with **no `-ot`** at 32K/`-ub 128`/q4_0 KV:

1. **Residency: PASS.** Peak dedicated **10.019 GiB** (1.5 GiB under the line), growth +0.047, absolute shared 0.337 GiB - no DDR4 ballast at all. The dry-run budget predicted ~10.0 GiB process: **19 MiB error on a 9 GiB file.** The jetsam pricing tool is validated twice now (11/29: 11 MiB; tonight: 19 MiB).
2. **Speed: the `-ot` hybrid has a measured price for the first time.** L5 fully resident ran prefill **77.16 t/s** (+16.4% vs C0's 66.32) and decode **17.43 t/s** (+12.4% vs C0's 15.50). Reading it the other way: the shipped `-ot` split costs ~10.8 t/s prefill and ~1.9 t/s decode versus full residency. A future quality-safe no-`-ot` build buys speed, not just clean VRAM.
3. **Quality: DEAD.** The frozen G2 gate ABORTED at item 1 - deterministic HTTP 500, `Unexpected empty grammar stack after accepting piece`, reproduced once. All 10 tool-call items 500 identically; the supplement run scored **0/20** (the 10 code/json/debug items all `finish=length` and failed grading). The shipped build's failure set (G2-04/06/09/15/18/19) is a strict subset of L5's. Ruled DEAD per 6700XT 2026-11-30; the grammar fault is noted and PARKED (`inferred`: b12615 constrained-decoder fault specific to degenerate 1-bit outputs; untested whether it generalizes).

**Diet ladder final record: 0-for-3.** L3 6/20, probe86 3/20, L5 0/20 + grammar crash. Every "shrink the GGUF" rung has died on quality while the launch-flag levers deliver real VRAM at honest prices. The plan of record - Q4G32/Q2G32 hybrid with loop-pinned `-ot` - stands unchallenged.

## Anchors for future comparisons (measured tonight)

- C0 (`-ub 128`, shipped build, with `-ot`): process peak 8.867 GiB; prefill 66.32; decode 15.50; load 4.6 s warm.
- Sealed night run (`-ub 512`, same build/flags): 11.366 GiB; prefill 79.22; decode 16.35.
- L5 (no `-ot`, 8.988 GiB file): 10.019 GiB; prefill 77.16; decode 17.43.
- Trade line: `-ot` hybrid saves 1.15 GiB VRAM versus full residency of this file size, at -12% decode / -14% prefill.

## Honest deviations (disclosed by the runner, accepted)

1. Copilot/Dropbox/Edge were NOT closed (6700XT's live windows over RDP); every census recorded them as-is at 249.6 MiB.
2. `scripts/load_breakdown.ps1` has no `--fit-target` parameter; the C1 ledger came from a separate load-only `-lv 4` run with the exact C1 flags.
3. The gate script ran with `--label SPEC004-L5-release` so it could not overwrite the shipped build's sealed output file.
4. The supplement G2 (errors scored as FAIL) is labeled NOT the frozen gate; the frozen gate's own result is ABORTED.
5. Probe JSON `spec`/`question` fields carry SPEC-003 template text (labels are correct; numbers unaffected).
6. The L5 fill ran with the RDP session Disc (per the frozen requirement); 6700XT reconnected mid-gates with no measured impact.

## Artifacts

- Per-cell probe: `reports/spec003_G1_residency_SPEC004-{C0-anchor,C1-fit-target,C2-ub96,C3-b1024,C5-stack,L5-release}.{json,csv}`
- Server logs: `reports/serve_spec004_*.{out,err}.log` (unique per cell; C4 abort included)
- Ledgers: `reports/ledger_spec004_C0-anchor_*.err.log`, `reports/ledger_spec004_C1-fit-target_*.err.log`
- Supplement: `reports/spec004_L5-release_G2_SUPPLEMENT_204428.json` + repro scripts `reports/spec004_l5_repro_G2-01.py`, `reports/spec004_l5_g2_supplement.py` (copied from temp for chain-of-custody)
- Ruling: appended to the spec's Result log, 2026-11-30
- RDP signal: `D:\Shared_3D2A\READY.md` (three blocks, both timestamps verified)

*~1,050 words | ~4 min read*

**Staleness:** all evidence measured 2026-11-30 on engine b12615. Re-verify lever behavior if the engine moves past b12615 (`⚠️ STALE - re-verify` after a build change).
