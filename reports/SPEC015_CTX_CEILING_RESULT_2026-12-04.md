# SPEC015 — Context Ceiling Without Vision (`-c` sweep) Result — 2026-12-04

**spec_id:** SPEC015-CTX-CEILING v1.1 · **run:** 2026-12-04 evening queue, GLM-5.3 at the helm (ordered: "how much ctx can we grow to fill that space when vision is absent... let's fins out"; compact cell added mid-run on the Architect's order)
**engine:** `llama-server.exe` b12917 (`DDCDAEF9...`, mechanically re-verified) · **model:** `Caveling-2-Mini-NVFP4` + DSpark `n-max 2` · **single lever:** `-c` (no `--mmproj` in any cell; all other flags byte-identical to sealed V2-5)

## The Answer to "What Number Is Bigger?"

**VRAM is not the constraint. Time is.** The card holds a 160K window without breaking a sweat, and even a 57K-token live fill only pushed total adapter memory to `11.07 GiB` (line: 11.5). But the two currencies that actually run out are prefill minutes and decode-at-depth speed:

| Config | Fits VRAM? | Cold fill cost | Decode at depth | Verdict data |
| :--- | :--- | :--- | :--- | :--- |
| **Vision @ 32K** (SPEC014) | `10.601 GiB` idle | 6.2 s warm / ~5.4 min compact (`23.4K` fill, S15-F) | `22.44 t/s` battery mean | 3-gate validated daily driver |
| **Text @ 64K** | `10.532 GiB` idle | ~`8-10 min` (`inferred` from 73 t/s at 23K, 35 t/s at 57K) | `20.0 t/s` idle probe | Fits easily |
| **Text @ 128K** | `10.529 GiB` idle | `~25-30 min` (`inferred`) | `17.86 t/s` idle probe | Fits; decode starting to sag |
| **Text @ 160K, 57K filled** | **`11.072 GiB`** peak adapter | **`27.1 min` observed** (57,223 tok @ 35.2 t/s avg) | **`16.88 t/s` observed** — **below the frozen 18.5 floor** | **G2 FAIL: not daily-usable at this depth** |

**Frozen gate tally: G1 PASS (residency), G2 FAIL (decode-at-depth `16.88 < 18.5` at 57K in the 160K window).** Per the frozen bars, big-context text-only is VRAM-feasible but fails the daily-driver usability floor at depth. Deltas, no verdict — the Architect judges whether rare-but-huge windows beat frequent-but-cheap ones.

## The Compact Stall, Priced (S15-F, the Architect's mid-run order)

At pi's real session shape (32K window, 23,423-token history):

| Phase | Wall | Rate |
| :--- | :--- | :--- |
| Cold fill (fresh server) | `320.8 s` | `73.01 t/s` |
| Warm append (byte-stable prefix) | **`6.2 s`** | — |
| **Compact sim** (rewritten opening -> prefix cache miss -> full re-prefill) | **`321.9 s`** | `72.76 t/s` |

**One auto-compact costs ~5.4 minutes of dead air — 52x a warm turn.** This measures, on this card, exactly what the KV-prefix-stability record (candidate fact `llamacpp.kv_prefix_stable_prompt_no_variables_20261204`, committed `eea08f4` in the parallel OpenCode session) warned about: llama.cpp reuses cache only up to the first differing token; compaction, LexRank-style trimming, and per-turn prompt variables are one disease. Mitigation ladder, cheapest first: byte-stable system prompts (free), compacts at natural boundaries (unavoidable but schedulable), bigger windows (rarer compacts, but each one is longer — see the 27-min fill at 57K).

## Sweep Raw Numbers (all `observed`)

| Cell | `-c` | Idle `proc_ded` (GiB) | 256-tok idle probe (t/s) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| A | 65,536 | 10.532 | 20.16 | health 200 @ 9 s |
| B | 98,304 | 10.588 | 20.00 | |
| C | 131,072 | 10.529 | 17.86 | idle flat -> v1.1 deviation |
| D | 163,840 | 10.513 | 17.05 | matrix complete, all trivially under the line |
| E-DEPTH | 163,840 (57,223 filled) | peak 10.61 | **16.88** | fill `1,625.5 s`; growth `+0.10` ded / `+0.55` shared / adapter `10.975 -> 11.072` |
| F-REDO | 32,768 (23,423 filled) | 10.484 | — | compact sim cell, see table above |

Disclosed oddities (kept honest, not smoothed over):

1. **Idle VRAM is flat across `-c`** — KV pages materialize on write under WDDM/Vulkan (`inferred` cause), so idle probes under-count KV. The depth fills (E, F) carry the real residency numbers. See the spec's v1.1 deviation.
2. **KV materialization measured far below the LOOP_ANATOMY forecast**: ~+0.10 GiB for 23.4K filled (F) and ~+0.10 for 57K filled (E), vs the anatomy's ~0.3 GiB per 32K. Directionally consistent (cheap), magnitude inconsistent between cells (`unexplained`; the measured peaks are the record, the forecast was not confirmed).
3. **Bigger `-c` drags decode even when empty**: the 256-tok probe fell 20.16 -> 17.05 t/s from 64K to 160K with near-zero depth (one small sample per cell; `observed` with a small-sample caveat).
4. **F attempt 1 was invalid** (probe script bug: 16-token prompts), kept as data, fixed and rerun. See Deviations.
5. Event log Level 1/2 = 0 across every sweep; clean stops between all cells; router restored post-run (`PID 3176`, health 200 @ 6 s).

## Artifacts

- Serve logs (gitignored, on disk): `reports/serve_spec015_<cell>.{out,err}.log` for PRE? no — for A/B/C/D/E/F/F-REDO.
- Fill + compact raw: `reports/spec015_e_fill_reply.json`, `reports/spec015_e_fill_vram.csv` (368 milestone samples, pre-boot NA rows present), `reports/spec015_f_redo_phase{1,2,3}*.json`, `reports/spec015_f_phase*.json` (invalid attempt 1, kept).
- Helpers committed: `scripts/serve_spec015.ps1`, `scripts/measure_vram_spec015.py` (house PID-scoped probe), `scripts/fill_ctx_spec015.py`, `scripts/compact_sim_spec015.py`.
- Cross-linked memory records (parallel session, 2026-12-04): candidate facts `workflow.lexrank_session_diversity_watch_20261204` (hypothesis) and `llamacpp.kv_prefix_stable_prompt_no_variables_20261204` (documented). This run converts their warning into a measured price: **~5.4 min per compact at pi's shape.**

## Environment Disclosure (added 2026-12-04 post-run, Pan Pan Pan)

The Architect reported (2026-12-04 evening) a BIOS change on 2026-12-02/03 that was unlogged at run time: **ReBAR corrected to fully enabled (was partial), PXE enabled, HDMI display left on the GPU.** All SPEC015 cells (2026-12-04) are post-change; the sealed 32K idle/peak anchors they lean on (V2-5 `10.387 GiB`, SPEC010) are pre-change. VRAM deltas of a few tenths of a GiB and the idle-decode probe numbers therefore carry an environment caveat. Full record: endo `MEMORY/FACTS.jsonl` fact `hardware.bios_env_change_rebar_pxe_hdmi_20261202_03`. Tonight's cells are internally consistent (single evening, single environment) and stand as the first clean post-change baseline; the clean falsification test is a same-environment A/B re-anchor of the text-only daily driver (hypothesis, not yet run).

## Deltas, No Verdict (6700XT judges)

- Vision (SPEC014) costs `+0.214 GiB` and `-2.9%` battery decode.
- Context past 64K costs VRAM almost nothing, prefill minutes linearly, and decode-at-depth superlinearly (`16.88 t/s` at 57K, below the 18.5 floor).
- The compact tax is `~5.4 min` today; raising the window makes it rarer but longer.
- Suggested reading of the data (crew's, not a verdict): the sweet spot for a pi-shaped daily driver stays near 32-64K with a byte-stable prompt; big windows are for read-the-whole-corpus missions where a 27-minute load is acceptable. Held per §5: README and preset edits await the Architect's call.
