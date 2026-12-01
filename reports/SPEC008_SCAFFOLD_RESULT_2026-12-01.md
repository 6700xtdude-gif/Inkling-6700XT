# SPEC008 Result — The Wiring Is Load-Bearing, But Full Residency Buys It Back (2026-12-01)

**Spec:** `SPEC008-SCAFFOLD-Q4K` v1.0, frozen before GPU (commit `9a2717d`)
**Order:** 6700XT, 2026-12-01 — "I'm not wiling to go q3 anything, set up the tests for th eother optimizations ... rolling out this testing orver night and keep an eye on things, like amd driver crashes?" plus button approvals: unattended overnight (superseding the standing no-unattended-night-runs watch condition), local requantize (0 CU), fresh S0 anchor. Night watch handed to GLM-5.3: "you have teh night watch sailor."
**Runner:** GPT-5.6-Luna subagent (opencode-go), three dispatches, two parent-side launcher fixes (`03744b1`, `ca8caeb`) — all root-caused, PRETEST-verified, and deviation-logged. Zero GPU time lost to the aborts; zero driver events all night (3 clean watch sweeps + runner sweeps).
**Engine/model:** hashes re-verified by the runner preflight — engine `4D328C98...D541B3E`, shipped `3666D88D...677F0AF`; S1 `EA43EE8C...A5DEF` (10.995 GiB, exactly ONE tensor changed: output.head Q6_K→Q4_K); S2 `E5193D20...31D2C` (10.590 GiB, L2_output_only recipe, experts byte-identical to shipped).

## 1. The battery

| Cell | Config | G2 | Failed IDs | G1 peak | G3 decode | Wall |
| --- | --- | --- | --- | --- | --- | --- |
| S0 anchor | shipped, `-ot`, ub 512 | **14/20** | 04, 06, 09, 15, 18, 19 | 11.271 GiB | 17.22 t/s | 16m |
| S1 | out-cut only, `-ot` | **11/20** | + 07, 08, 16 | 11.159 GiB | 17.19 t/s | 21m |
| S2 | scaffolding recipe, `-ot` | **10/20** | + 08, 12, 14, 16 | 10.864 GiB | 17.48 t/s | 21m |
| S3 | SAME S2 file, no `-ot`, ub 128 | **13/20** | + 16 only | **11.482 GiB** | **19.37 t/s** | 16.5m |

S3b not triggered (G1 peak 11.482 ≤ 11.5 GiB, per the frozen rule). All cells: seed 6700, temp 0, held-out 20, exit 0, dedicated growth ≤ 0.005 GiB, zero spill.

## 2. Findings (`observed`, all from the gates JSONs)

1. **The anchor reproduces the sealed record exactly.** 14/20, the identical six-failure set, 11.271 GiB peak (matching the 11/29 night run to three decimals). Harness reproducibility: proven across a driver re-import and a week of sessions.
2. **The "near-zero-risk" 114 MiB output-head lever costs 3 G2 points.** S1 = 11/20. Community lore says `output.weight` Q6_K→Q4_K is free quality-wise; on this model/harness it is not — the final vocabulary projection is load-bearing.
3. **The scaffolding recipe in exile is the worst build of the night** (S2, 10/20) — but **the same file, fully resident, recovers three of the four extra failures** (08, 12, 14 flip back to PASS at no-ot placement). Disclosed confound: S2 vs S3 differ by the frozen recipe pair (`-ot` removal + ub 512→128); no flag-by-flag attribution is claimed.
4. **Full residency delivers the speed win, on the second file to prove it.** S3 decode **19.37 t/s = +12.5% vs the anchor**, matching the L5 trade line (JETSAM 2026-11-30: `-ot` exile costs ~1.9 t/s). G1 11.482 GiB — under the 11.5 line, shared growth 0.069, idle shared only 0.377 GiB (quiet desktop).
5. **TYPE_42-on-Vulkan: hypothesis → observed.** The forge's custom ~2.25 bpw outer blocks load, serve, and pass 13/20 with no CPU exile and no Vulkan kernel fault — the one real technical unknown of the night survived a full battery.
6. **G2-16 is the canary.** It is the only failure S3 adds vs the anchor — and the same schema/JSON item that the SPEC007 reasoning stack broke. G2-16 fails under EVERY output.head cut (S1, S2, S3). Structured JSON is this model's most quantization-fragile skill.

## 3. Verdict per the frozen criteria (deltas, no verdicts — 6700XT judges)

- **S1: H0 stands** — the output-head cut is NOT quality-neutral (regression, −3).
- **S2: H0 stands** — the scaffolding diet does not hold at exile placement (−4).
- **S3: mixed-positive** — quality −1 vs anchor (G2-16 only, the recurring canary) while delivering the full-residency prize: fits under the line at 32K, +12.5% decode. Per criteria the G1/G3 predictions held (11.482 vs ~11.62 predicted; +12.5% vs +10–12% expected).
- **Diet ladder all-time: 0-for-6.** L3 6/20, probe86 3/20, L5 0/20, S1 11/20, S2 10/20, S3 13/20. Every cut below the shipped build — experts or wiring — has cost quality. The shipped Q4G32/Q2G32 hybrid is a confirmed local optimum.
- **The one honest fork left:** S3's only casualty traces to the requantize-stacked emb/out cuts (and it may be the *stacking*, not the Q4_K target itself — the clean QAD forge path has never placed healed Q4_K on emb/out from original weights). A clean Colab forge (~17 CU) served no-ot is the natural SPEC009 candidate: if it holds 14/20 at 19+ t/s fully resident, the whole shape of the plan of record changes. Untested — `hypothesis`.

## Raw artifacts

- `reports/spec003_gates_SPEC008-{S0-anchor,S1-outq4k,S2-scaffold,S3-fullres}.json` — full per-item batteries
- `specs/SPEC008-SCAFFOLD-Q4K/TEST_SPEC.md` — frozen spec + append-only result/deviation logs (runner entries + parent fixes)
- `reports/requant_spec008_{s1,s2}_20261201.txt` — build logs; `reports/jetsam_maps/` — frozen maps
- `reports/spec008_watch_20261201.log` — 3 clean 30-min driver sweeps
- Serve logs: `reports/serve_spec008_*.out.log` / `.err.log` (untracked per repo `*.log` convention)

~640 words | ~3 min read
