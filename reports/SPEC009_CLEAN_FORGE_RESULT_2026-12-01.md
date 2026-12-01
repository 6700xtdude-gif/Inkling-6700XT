# SPEC009 Result — The Canary Was A Stacking Artifact, But The Exile Still Buys The Last Point (2026-12-01)

**Spec:** `SPEC009-CLEAN-FORGE` v1.0, frozen before any CU spend (Inkling `31f6dad`)
**Order:** 6700XT, 2026-12-01 — button pick "SPEC009 clean forge (~17 CU)", then personally launched the Colab forge on an **L4** (allowed by the frozen "T4 or L4" tier question), canary 8 steps/layer, seed 6700, `ALL DONE` confirmed, runtime deleted.
**Forge side (Colab):** 0/12 core reverts; outer healed 00/03/05/20/21/22/23 (−19% to −32%); outer reverted 01/02/04/18/19; quantize on Colab-side llama.cpp master `e5cd6e3`. The gates judge the output file, not bit-parity.
**Engine/model (re-verified tonight, `observed`):** serve engine `4D328C98...D541B3E` (`b12615`, unchanged); shipped anchor `3666D88D...677F0AF`; CleanS2 on disk 10.59 GiB with SHA-256 `6BBB943B...BB90511` — **exact manifest match** to the Colab export hash.

## 1. The homecoming

Drive folder `SPEC009_Inkling2_QAD` → gdrive CLI pull (two hiccups, both recovered: a 120s-timeout kill on the first attempt, then a Drive shared per-minute API rate limit 403 that cooled off in ~60s; retry clean, hash passed on the first complete file). PRETEST (no `-ot`, ub 128): health OK ~10s, model resident ~5s, clean stop, no TYPE_42/Vulkan complaints. CleanS1 (bonus control, 10.884 GiB, `64c7e8ca...f58a0e6`) stays parked on Drive until ordered.

## 2. The battery

| Cell | Config | G2 | Failed IDs | G1 peak | G3 decode | Wall |
| --- | --- | --- | --- | --- | --- | --- |
| C0 anchor | shipped, `-ot`, ub 512 | **14/20** | 04, 06, 09, 15, 18, 19 | 11.271 GiB | 17.12 t/s | ~16.5m |
| C1 cleanres | CleanS2, no `-ot`, ub 128 | **13/20** | 01, 06, 08, 09, 15, 18, 19 | **11.482 GiB** | **19.36 t/s** | ~18m |
| CS1 clean | CleanS1, `-ot`, ub 512 (post-brief addendum) | **12/20** | 04, 05, 06, 09, 15, 18, 19, 20 | 11.159 GiB | 17.2 t/s | ~20.4m |

C2 not triggered (G1 peak 11.482 ≤ 11.5 GiB line, per the frozen rule). All cells: seed 6700, temp 0, held-out 20, runner exit 0, dedicated growth ≤ 0.005 GiB, zero spill, **zero GPU/driver events** (sweeps between and after both cells).

## 3. Findings (`observed`, all from the gates JSONs)

1. **The anchor reproduces the sealed record a third time.** 14/20, the identical six-failure set, 11.271 GiB peak; decode 17.12 vs the record's 17.22 t/s (run-to-run noise).
2. **C1's headline is S3's headline, digit for digit.** 13/20 @ 19.36 t/s (S3: 19.37), G1 11.482 GiB in both. Stacked or clean, a no-ot fully-resident build lands on the same numbers.
3. **G2-16 lives.** The recurring schema/JSON canary — dead in every prior output-head-cut cell (S1, S2, S3) — **passes on the clean single-step map**. Per the frozen criterion, that is the H1 signal: the *stacked requantize* killed the canary, not the Q4_K map itself. The stacked-roundings hypothesis is confirmed for the canary.
4. **But the count did not move: 01 and 08 died instead.** Both new casualties share one failure mode — no tool_call emitted within the 2048-token budget (the model narrated instead of calling). Meanwhile **G2-04 healed** — failing in every battery cell since SPEC003, passing here for the first time. Net vs S3: −04 −16 +01 +08 = same 13/20.
5. **Watch items:** 07/12/14 PASS (12/14 were S2's casualties, 07 was S1's); 08 FAIL (S1's casualty returns). The single-step map shuffles *which* items sit on the quality cliff edge; it never adds headroom.
6. **TYPE_42-on-Vulkan, single-step provenance: clean.** PRETEST + full battery with zero kernel faults and zero driver events — the custom outer blocks remain load-and-serve safe on this stack.
7. **Diet ladder, all-time: 0-for-7.** L3 6/20, probe86 3/20, L5 0/20, S1 11/20, S2 10/20, S3 13/20, C1 13/20. Nothing below the shipped hybrid has ever held 14/20.

## 4. Verdict per the frozen criteria (deltas, no verdicts — 6700XT judges)

- **Headline H1 (≥14/20 at ~19+ t/s fully resident): NOT met.** C1 = 13/20. The plan of record stands: the shipped Q4G32/Q2G32 build with its `-ot` CPU exile remains the only 14/20 configuration ever measured, and the exile stays.
- **The canary sub-question: H1 signal.** The clean forge proves stacked requantization — not the Q4_K target — was G2-16's killer. The "why" is answered even though the "whether" is denied.
- **The honest one-liner:** full residency always costs exactly one point, and *which* point it costs depends on how the map was made. The clean map buys back the canary (and heals 04) but drops two tool-emission items. The shipped build's exile remains the confirmed optimum.

## 5. Addendum — the CleanS1 bonus cell (ordered by 6700XT post-brief, 2026-12-01)

After the C0/C1 verdict brief, 6700XT ruled via buttons: **"Run CleanS1 first"** (public push held). The bonus control — same output-head lever as SPEC008 S1, but forged clean from original precision — served at S1-mirror config (`-ot`, ub 512). Clean pull, hash match `64C7E8CA...F58A0E6`, zero driver events.

- **CS1 = 12/20 @ 17.2 t/s, G1 11.159 GiB** (stacked S1: 11/20 @ 17.19, same 11.159 GiB).
- **All three stacked casualties resurrected: 07, 08, 16.** The canary lives in its second clean build — the stacking-artifact finding is now confirmed twice, independently.
- **Two new casualties: 05** (no tool_call within budget) **and 20** (length, missing markers).
- **G2-04 still fails here** — its C1 pass was a full-map/full-residency effect, not a general clean-map effect.
- **vs anchor: 12 vs 14.** The clean output-head cut still costs −2 — the "near-zero-risk" lore stays falsified even done cleanly — but the stacked S1's −3 overstated the cut's own cost by one point (two of its four extra deaths were stacking artifacts).

The CS1 cell strengthens the C0/C1 read: clean single-step quantization consistently resurrects stacking casualties, but in no configuration measured tonight — C1 fully resident (13/20) or CS1 in exile (12/20) — does it reach anchor parity. The shipped build's 14/20 remains untouched, and the ruling returns to 6700XT.

## Raw artifacts

- `reports/spec003_gates_SPEC009-{C0-anchor,C1-cleanres,CS1-outq4k}.json` — full per-item batteries
- `specs/SPEC009-CLEAN-FORGE/TEST_SPEC.md` — frozen spec + append-only result/deviation logs (tonight's entries included)
- `reports/serve_spec008_{PRETEST,C0,C1}_20261201_*.err.log` — boot logs (untracked per repo `*.log` convention)
- Colab-side: forge notebook output quoted in session record; GGUFs on Drive folder `SPEC009_Inkling2_QAD` with manifest hashes

~620 words | ~3 min read
