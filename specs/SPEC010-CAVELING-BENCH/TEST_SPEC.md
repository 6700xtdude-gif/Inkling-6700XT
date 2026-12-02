# SPEC010 — Caveling-2-Mini NVFP4 + DSpark: Hour 1-2 priority cells

**spec_id:** SPEC010-CAVELING-BENCH · **version:** 1.0 · **created:** 2026-12-01 (frozen before any GPU battery)
**author:** GLM-5.3 (OpenCode, opencode-go), ordered by 6700XT: "You have the helm on SPEC010 (freeze TEST_SPEC.md first, standing Event Log driver watch between cells, delegate to Haiku or Luna as you see fit). Run Hour 1-2 priority cells C1 (Caveling-NVFP4 baseline), C2 (Caveling-NVFP4 + DSpark), and C3 (shipped 11.11 GiB Inkling anchor + DSpark) ... Hold overnight cells until I give you the night-watch nod."
**driver:** GLM-5.3 parent drives all cells directly (Haiku/Luna delegation authorized but not exercised — the queue is strictly serial, one GPU job at a time, with between-cell event-log judgment; for a 3-cell ~75-min queue the handoff risk outweighs the value, per the SPEC008 wrapper-abort lessons).
**engine:** llama.cpp b12615 (`a818a46f3`), llama-server SHA-256 `4D328C9876F66F8EE3863766AC78F5794E073497C752D6CEA0E3CBE54D541B3E`.
**seed:** 6700 everywhere. **temp:** 0.0. **context:** 32K, `q4_0` K+V, `-fa 1`, `--load-mode none`, `-ngl 99`, `--jinja`.

---

## 1. Question

1. **C1 (quality):** does the community Caveling-2-Mini NVFP4 build cure the shipped anchor's four loop failures (`G2-04, 15, 18, 19`) and beat its 14/20 G2 record?
2. **C1 (speed):** what does NVFP4 actually decode at on this rig's Vulkan backend? (never measured here — `documented` type-support, `hypothesis` performance)
3. **C2:** what speed lift and accuracy delta does the DSpark MTP drafter add on top of Caveling at `--spec-draft-n-max 2`?
4. **C3:** what pure speed lift does the same DSpark drafter add to the shipped 11.106 GiB Inkling anchor (the current plan-of-record winner)?

## 2. Frozen build record (sealed on CREW_BOARD by AGY @ 2026-12-01 21:18; re-verified locally at freeze)

| File | Size | SHA-256 |
| --- | --- | --- |
| `C:\models\Caveling-2-Mini-NVFP4.gguf` | 18,233,040,256 B (16.97 GiB) | `ee853ce261856ba163a3a7b57712fb6c0302065257ed4359fbe1856979126117` |
| `C:\models\dspark-Caveling-2-Mini-Q8_0.gguf` | 404,128,928 B (0.365 GiB) | `a042ef0a944da93159ca28a31537098a80421e26dff6de577598bec08182ea87` |
| `C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf` (anchor, unchanged) | 11,925,312,288 B (11.106 GiB) | `3666D88D70FF8465142B3EFC38E05EE7E8135BFDE08B79086EC372858677F0AF` |

- Caveling header split (AGY, `documented`): core experts blk.6-17 NVFP4 = 6.407 GiB; attn+dense+convs (168 tensors, tuned BF16) = 1.340 GiB; emb+out Q8_0 = 0.917 GiB; outer experts blk.0-5,18-23 NVFP4/Q8_0 = 8.306 GiB; vision = 0.000 GiB (stripped).
- VRAM forecast with loop-pinned `-ot` (AGY, `inferred` from header split): 8.664 GiB model + 0.355 GiB 32K q4_0 KV + 0.857 GiB compute at `-ub 128` = **~9.88 GiB** (C1), **~10.24 GiB** with the DSpark draft resident (C2). C3 forecast: anchor's sealed 11.271 GiB peak + ~0.365 GiB drafter + draft overhead = **~11.6-11.7 GiB** (`inferred`), marginally over the 11.5 GiB G1 line — measured, not assumed; contingency frozen in §3.
- DSpark drafter is byte-identical to the base Inkling-2-Mini MTP drafter (AGY, `documented`) — compatible with both the Caveling target and the shipped Inkling anchor.
- Engine speculative support (`observed` at freeze, `llama-server --help`, b12615): `--spec-type ...draft-dspark...`, `--spec-draft-n-max`, `-md/--spec-draft-model`, `-ngld/--spec-draft-ngl` all present. `ggml-vulkan.dll` NVFP4 support: AGY-confirmed (`documented`); the first live Vulkan NVFP4 serve on this rig stays `hypothesis` until PRETEST.

## 3. Cells (one GPU job at a time, in order)

Shared flags every cell: `-ngl 99 -c 32768 -np 1 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080` plus loop-pinned `-ot 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU'`.

| Cell | Model | Delta vs shared | Draft flags |
| --- | --- | --- | --- |
| **PRETEST** | Caveling NVFP4 | `-ub 128` | none — health poll + clean stop only, no battery |
| **C1-caveling** | Caveling NVFP4 | `-ub 128` | none |
| **C2-caveling-dspark** | Caveling NVFP4 | `-ub 128` | `-md C:\models\dspark-Caveling-2-Mini-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 -ngld 99` |
| **C3-anchor-dspark** | shipped anchor `3666D88D` | `-ub 512` | same as C2 |
| **C3b-anchor-dspark-ub128** (contingency ONLY if C3 health fails, spills, or G1 peak > 11.5 GiB) | shipped anchor | `-ub 128` | same as C2 |

`-ngld 99` disclosure: forces the 0.365 GiB Q8_0 drafter GPU-resident. Not in the mission brief's minimal flag list, but consistent with the board's own VRAM forecast ("~10.24 GiB with DSpark draft"), and a CPU-resident drafter would sandbag the exact speed lever C2/C3 exist to measure. All other draft params left at engine defaults.

Battery per cell (sealed SPEC003 gates runner verbatim):
`uv run python colab/run_spec003_gates.py --base-url http://127.0.0.1:8080 --label SPEC010-<cell> --max-tokens 2048 --timeout 180`
(prompts default = held-out 20 `colab/data/heldout_pi_smoke_20_seed6700.jsonl`; gates JSON lands in `reports/spec003_gates_SPEC010-<cell>.json`.)

Launcher: `scripts/serve_spec010.ps1` — new parameterized wrapper over the sealed SPEC008 flag set plus the draft flags (call-operator form so the `-ot` regex passes exactly; absolute-path logs). Execution mechanics only; PRETEST-verified on the C1 config before any battery time is spent (SPEC008 S0-abort lesson).

## 4. Preflight (before PRETEST; re-checked before each cell)

1. SHA-256 of all three models + engine re-verified (`Get-FileHash`) — hash-before-spend; result recorded in the Result log.
2. GPU idle: no `llama-server`/`llama-bench` processes, port 8080 free (`observed` at freeze: clear).
3. Event-log baseline: `Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddHours(-1)} -ErrorAction SilentlyContinue` — record count.
4. PRETEST: launch C1 config, poll `http://127.0.0.1:8080/health` to 200 (timeout 120 s), clean stop, confirm VRAM released. NVFP4/Vulkan load failure here = recorded abort of the Caveling lane ONLY; C3 (anchor lane) still stands.

## 5. Watch conditions + crash protocol (frozen; SPEC008 §5 verbatim)

Between every cell (after server stop, before next launch):
`Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddMinutes(-20)} -ErrorAction SilentlyContinue | Select-Object TimeCreated, Id, ProviderName`

- **TRIP:** any `atieclxx` / `amdkmda` / `amd` provider fault (Event 1000/1001), any 6008 bugcheck, any WHEA display event, OR llama-server dies mid-battery with a non-empty `.err.log`.
- **On trip:** kill any llama-server process, HALT THE QUEUE, append `STATUS: ABORTED` + raw event lines + timestamps to the Result log, make NO further GPU attempts, NO auto-retry, NO DDU (that runbook requires 6700XT at the wheel).
- Expected-fail carve-outs: a PRETEST NVFP4/Vulkan load failure aborts the Caveling lane only (C3 anchor data stands); C3 VRAM tightness triggers the frozen C3b fallback (not a trip).

## 6. Criteria (deltas, no verdicts — 6700XT judges over coffee)

- **C1 vs anchor record** (SPEC009 C0 / SPEC008 S0, same day + same engine: 14/20, fails `04/06/09/15/18/19`, 17.12-17.22 t/s): headline G2 score, and the four loop IDs `04/15/18/19` specifically. DISCLOSED: this comparison crosses two levers (model AND `-ub 128` vs the anchor's `-ub 512`); the clean single-lever cells tonight are C2-vs-C1 and C3-vs-SPEC009-C0.
- **C2 vs C1:** pure DSpark-on-Caveling delta (same model, same flags, one lever): decode tok/s lift, G2 delta, G1 delta.
- **C3 vs SPEC009 C0-anchor** (identical config record sealed this morning: ub 512, `-ot`, no draft, 14/20 @ 17.12 t/s, G1 11.271 GiB): pure DSpark-on-anchor delta. G3's 35 t/s line is informational here, not a cell pass/fail.
- **G1 line (sealed gates logic):** peak dedicated ≤ 11.5 GiB + growth ≤ 0.15 GiB; shared only alarms on gigabyte-scale eviction. The C3 forecast sits over the absolute line — measured, not assumed; C3b is the frozen fallback.
- Comparisons are valid only within this battery plus the same-day SPEC009 records (same engine build, same sealed runner, same 20-prompt battery).

## 7. Hard limits

- **Overnight cells are HELD** until 6700XT's explicit night-watch nod (frozen by his order, not runner's choice): draft-depth sweep, Q4_K_M pull, SPEC011 Colab GGUF pulls.
- No README/FACTS/DIGEST/memory writes; no commits or pushes; no downloads; no new quantize runs. Seal = files on disk (this spec + gates JSONs + serve logs + the CREW_BOARD append); bedtime review by 6700XT + AGY.
- One GPU job at a time; server stopped cleanly between cells; absolute paths everywhere.

## Held queue (overnight — ONLY on 6700XT's night-watch nod)

1. DSpark `--spec-draft-n-max` sweep `2/3/4` on the winning build(s).
2. If C1's NVFP4 tok/s disappoints: pull `Caveling-2-Mini-Q4_K_M.gguf` (18.40 GB) and compare.
3. If 6700XT launches the SPEC011 Colab forge: pull the finished GGUF(s) from Drive, SHA-256 verify, run 32K residency + 20-prompt G2 gates.
4. Stop all servers cleanly when done; leave a morning brief on the board.

## Result log (append-only)

_(entries appended below as cells complete; no hand-typed numbers)_

- 2026-12-01 PREFLIGHT (GLM-5.3, all `observed`): SHA-256 re-verified via `Get-FileHash` — Caveling `EE853CE261856BA163A3A7B57712FB6C0302065257ED4359FBE1856979126117`, dspark `A042EF0A944DA93159CA28A31537098A80421E26DFF6DE577598BEC08182EA87`, anchor `3666D88D70FF8465142B3EFC38E05EE7E8135BFDE08B79086EC372858677F0AF`, llama-server `4D328C9876F66F8EE3863766AC78F5794E073497C752D6CEA0E3CBE54D541B3E` — all four exact matches to the frozen §2 record. GPU idle + port 8080 free (no `llama-server` process). Event-log baseline Level 1/2 count (past hour) = 0. Engine spec-flag check: `llama-server --help` shows `--spec-type ...draft-dspark...`, `--spec-draft-n-max`, `-md`, `-ngld` (b12615).
- 2026-12-01 PRETEST-C1 (GLM-5.3, `observed`): Caveling-NVFP4 launched via `scripts/serve_spec010.ps1` (-ot, -ub 128, 32K q4_0 KV). Health 200 at 21:24:30; clean stop (`SERVER_STOPPED_CLEAN`, VRAM released). First live Vulkan NVFP4 serve on this rig — `hypothesis` §2 promoted to `observed` working. Model-side warnings recorded: `special_eos_id is not in special_eog_ids - the tokenizer config may be incorrect` (Caveling tokenizer quirk; watch for `length` finish reasons in the battery) and reasoning-preserve enabled by chat template. No `-ot` argument error, and the 16.97 GiB file loaded without VRAM blowout, so the loop-pinned CPU exile took. Logs: `reports/serve_spec010_PRETEST-C1_20261201_212421.out.log` / `.err.log`.
- 2026-12-01 C1-caveling: launched 21:25:34 (health 200), battery running (sealed gates runner, `--max-tokens 2048 --timeout 180`, label `SPEC010-C1-caveling`).
- 2026-12-01 C1-caveling — STATUS: COMPLETE (`observed`, runner exit 0): battery 21:25:39 -> gates JSON 21:36:06 (~10.5 m wall). **G2 17/20** — fails `G2-06` (wrong tool: powershell != write_file), `G2-09` (wrong tool: powershell != edit_file), `G2-18` (missing markers `0x1002`, `0x73DF`). The failure set is a strict SUBSET of the anchor's (anchor SPEC009 C0: 14/20, fails 04/06/09/15/18/19): **loop cures G2-04, G2-15, G2-19 all PASS; G2-18 still FAILS** (3 of the 4 target loop IDs). No `length`-runaway casualties — the tokenizer `special_eos_id` warning did not bite. **G1 peak dedicated 9.59 GiB** (growth 0.003; forecast ~9.88, close), shared growth 0.048 — clean pass. **G3 mean decode 13.77 t/s** (NVFP4 Vulkan first measurement — vs anchor's 17.12-17.22 t/s: NVFP4 costs ~20% decode speed). Wall time ~10.5 m vs anchor's ~16.5 m (shorter generations per prompt, model terminates cleanly). JSON: `reports/spec003_gates_SPEC010-C1-caveling.json`. Serve logs: `reports/serve_spec010_C1-caveling_20261201_212527.out.log` / `.err.log`. Between-cell event sweep: 0. Server stopped clean.
- 2026-12-01 C2-caveling-dspark — STATUS: ABORTED (observed, launch 21:36:48, exit code 1, NO battery, no gates JSON): deterministic pre-health model-load failure, not a GPU fault and not a protocol trip (event sweep 0). Raw error (twice — extra-model memory-measure pass at 0.00.805 s, then standalone draft load at 0.05.879 s): `check_tensor_dims: tensor 'joint_proj.weight' has wrong shape; expected 2816, 768, got 5120, 768, 1, 1` -> `failed to load draft model` -> `exiting due to model loading error`. Logs: `reports/serve_spec010_C2-caveling-dspark_20261201_213648.out.log` / `.err.log`.
- 2026-12-01 C2 diagnosis (GLM-5.3, 0 GPU, `observed`): GGUF header dump (stdlib parser, `Temp\opencode\gguf_header_dump_spec010.py`) shows Caveling and the shipped anchor are the SAME base family — both arch `inkling2_loop`, `embedding_length 2304`, `block_count 24` — so the C2 failure is NOT a target/drafter hidden-size mismatch. The drafter file `dspark-Caveling-2-Mini-Q8_0.gguf` is arch `dflash`, `block_count 3`, `embedding_length 2304`, carrying `joint_proj.weight [5120, 768]` (+ `joint_proj.bias [768]`). The b12615 dflash/dspark loader computes expected `joint_proj` out-dim `2816` (= 2304 + 512, `inferred`) from the file's own metadata — the drafter GGUF was written for a different (newer) llama.cpp joint-composition layout than the sealed engine. AGY's CREW_BOARD "confirmed compatible" was a flag-existence check, never a load test (Pan Pan Pan called: green check not testing its rule).
- 2026-12-01 DIAG-C2-dflash — STATUS: ABORTED (one falsification attempt, logged deviation): the same file re-served with `--spec-type draft-dflash` (its own arch tag) — identical `joint_proj` shape failure at 0.05.951 s, exit 1, no battery. The blocker is the file layout vs engine version, not the spec-type string. No further flag attempts made. Logs: `reports/serve_spec010_DIAG-C2-dflash_20261201_213953.out.log` / `.err.log`.
- 2026-12-01 C3-anchor-dspark — STATUS: ABORTED PRE-LAUNCH (blocked by the same observed failure): C3 uses the same drafter file, whose standalone load at the 0.05.879 s pass already failed target-independently (the check runs against the draft's own arch metadata). A third launch would reproduce the same error and add no information. The DSpark-on-anchor speed-lift question (§1.4) stays OPEN pending 6700XT's resolution call. GPU left idle: `GPU_LANE_CLEAR`, event sweep (30 min) = 0.

## Deviations log (append-only)

_(none at freeze)_

- 2026-12-01 (GLM-5.3): DIAG-C2-dflash was a one-flag deviation from frozen §3 — `--spec-type draft-dspark` -> `draft-dflash` (the drafter file's own arch tag) — as a single falsification attempt on the C2 load blocker. Zero battery time (server exited at load, exit 1). No further spec-type or flag attempts were made; the frozen flag set stands.
- 2026-12-01 (GLM-5.3, editing repair): the C1 result entry was accidentally replaced by the C2 abort entry during a Result-log append and was restored verbatim within one step; the file's final state contains both entries in order. Recorded for chain-of-custody honesty.
