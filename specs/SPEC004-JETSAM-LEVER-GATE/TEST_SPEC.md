---
spec_id: SPEC004-JETSAM-LEVER-GATE
version: 1
created: 2026-11-30
author: 6700XT (three rulings via OpenCode question tool 2026-11-30, quotes preserved in Decision log); spec drafted by GLM-5.3 (OpenCode, opencode-go)
repo_root: C:/Users/6700XT/.gemini/antigravity/scratch/Inkling-6700XT
question: What does each never-tested VRAM lever actually buy and cost on the shipped Q4G32/Q2G32 build at 32K (peak dedicated, shared growth, prefill/decode/load), and does the released Jetsam-L5 rung hold residency WITHOUT -ot and quality at G2 >= 10/20?
hypothesis: (a) each priced lever lands within roughly half-to-double its prediction: --fit-target 256 saves ~768 MiB, -ub 96 saves ~220 MiB beyond -ub 128's ~857 MiB compute buffer, -c 24576 saves ~86 MiB of KV, -b 1024 saves an unknown amount or nothing (data either way); (b) L5 at 32K/-ub 128/no-ot peaks ~10.0 GiB dedicated with fill growth <= 0.15 GiB and G2 >= 12/20. Falsified per lever if measured saving < 50% of prediction; for L5 if growth > 0.15 GiB or G2 < 10/20 (rung dies like L3).
engine: llama-server
engine_exe: C:/llama.cpp/llama-server.exe
engine_sha256: 4d328c9876f66f8ee3863766ac78f5794e073497c752d6cea0e3cbe54d541b3e (re-verified 2026-11-30 pre-freeze)
build_string: 1.0.0-dev build 12615 commit a818a46f3, Clang 22.1.8 win-x64
model_1_label: Q4G32-Q2G32-shipped
model_1_path: C:/models/Inkling-2-Mini-Q4G32-Q2G32.gguf
model_1_sha256: 3666d88d70ff8465142b3efc38e05ee7e8135bfde08b79086ec372858677f0af (re-verified 2026-11-30 pre-freeze)
model_2_label: Jetsam-L5-outer1bit
model_2_path: C:/models/Inkling-2-Mini-Jetsam-L5-outer1bit.gguf
model_2_sha256: fa57b198cf42dcfca6f22bc8a32b554bcc45ebb28b60ca37c95c7e05edd70f6f (9,650,865,696 B = 8.988 GiB; first recorded 2026-11-30 - the 11/29 L5 gate log died 19 s in and never captured a hash)
flags: -ngl 99 -np 1 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080
override_tensor: blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU
reps: 1
ubatch: [128]
depth: [0]
metrics: [peak_dedicated_gib, peak_shared_gib, shared_growth_gib, fill_prefill_tps, decode_tps, load_seconds, exit_code]
preflight: [gpu_idle, no_listener_9931_8080, hashes_match, vram_baseline_census, fit_target_flag_exists, detached_launch_pattern]
postflight: [stop_server, verify_no_listener, unique_logs, record_exit_codes]
router_exe: ""
router_args: []
router_host: 127.0.0.1
router_port: 9931
router_cwd: C:/Users/6700XT/.gemini/antigravity/scratch/Inkling-6700XT
vram_command: scripts/g1_residency_probe.py (per-process attribution, 2 s samples, JSON + CSV per cell)
output_dir: reports
source_1_file: reports/SPEC003_NIGHT_RUN_2026-11-29.md
source_1_role: baseline
source_1_quant: Q4G32-Q2G32 at -ub 512 q4_0 KV, SEALED - do not re-run
source_2_file: reports/MEMORY_LEDGER_2026-11-29.md
source_2_role: vram
source_2_quant: buffer ledger: compute 3,405/1,752/857 MiB at ub 512/256/128, KV ~355 MiB at 32K
source_3_file: reports/JETSAM_2026-11-29.md
source_3_role: vram
source_3_quant: jetsam ladder pricing, L3 failure, L5 unmeasured, parked-rung ruling
---

# Question

`reports/JETSAM_2026-11-29.md` section 8 lists five levers that were priced
but never run, and one ladder rung (L5 outer-1-bit) that was built but never
measured because its server died 19 s in. This spec turns that list into a
**tested jetsam menu**: for each lever, the measured VRAM saved (peak
dedicated and shared growth) and the measured speed cost (prefill, decode,
load time) on the shipped build at 32K - so that when a bigger model needs
the room, 6700XT picks rungs off a measured list instead of a guess.

L5 is included per 6700XT's explicit release on 2026-11-30 (see Decision
log). It tests two things at once: true full residency (no `-ot`, nothing in
DDR4 host buffers) and quality (the 20-prompt G2 that killed L3 at 6/20).

# Why this spec (context for a fresh session; no conversation history assumed)

The VRAM envelope, all `observed` unless noted:

- Card reports 11.98 GiB to Vulkan (12,272 MiB). Windows "12 GB" is not 12 GB.
- 32K/q4_0 KV costs ~355 MiB KV; compute buffer is the swing lever:
  ~3,405 / 1,752 / 857 MiB at `-ub 512 / 256 / 128`; fitter keeps a default
  1,024 MiB reserve (`--fit-target` claims ~768 MiB of it back, untested).
- Desktop floor over RDP, censused 2026-11-30: adapter-wide 258 MB dedicated,
  top processes dwm 93.6 + 77.0, explorer 41.2, copilotapp 31.0, Dropbox 29.7,
  copilotapphost 23.4, LogonUI 17.2, msedgewebview2 14.5 (MiB). Closing
  Copilot/Dropbox/Edge buys ~100 MiB - small but free. A heavy desktop with
  the dashboard open measured 1.976 GiB on 2026-11-29, so the floor swings
  ~0.26-2.0 GiB with session state; census every cell.
- With `-ot`, Windows reports the deliberate DDR4 host buffers (~3.7 GiB)
  in the Shared counter. That is ballast, not bilge. G1 therefore reads
  **incremental shared growth during the fill**, per 6700XT's ruling
  2026-11-30: growth <= 0.15 GiB passes; absolute shared is recorded but
  never gates while `-ot` is used.
- The sealed night run (ub 512, q4_0 KV, with -ot) is NOT re-run here:
  peak dedicated 11.366 GiB, growth +0.047 GiB. It is the ub 512 reference.

# Matrix - one lever per cell, each measured against C0

Base command for every C cell (only the cell's own lever differs):

```
C:\llama.cpp\llama-server.exe -m C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf `
    -ngl 99 -c 32768 -np 1 -ub 128 --load-mode none -fa 1 `
    --cache-type-k q4_0 --cache-type-v q4_0 `
    -ot 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU' `
    --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080
```

| Cell | Lever vs C0 | Prediction |
| --- | --- | --- |
| C0-anchor | none (ub 128 baseline; NOT sealed - night run was ub 512) | compute ~857 MiB, total process peak ~9.4 GiB (inferred) |
| C1-fit-target | + `--fit-target 256` | -768 MiB |
| C2-ub96 | `-ub 96` replaces `-ub 128` | -220 MiB further |
| C3-b1024 | + `-b 1024` (logical batch; hypothesis) | unknown or zero |
| C4-c24576 | `-c 24576` replaces `-c 32768` | KV -86 MiB |
| C5-stack | C0 + every lever that individually saved >= 100 MiB with prefill cost <= 10% | sum of winners |
| L5-release | model 2, NO `-ot`, `-ub 128`, `-c 32768`, else identical flags | process peak ~10.0 GiB, growth <= 0.15 GiB |

Cell order is fixed: C0 -> C1 -> C2 -> C3 -> C4 -> C5 -> L5. One server at a
time; port 8080 verified closed between cells. Wall-time budget: C cells
~10 min each, L5 ~45-60 min (load + 30K fill + 20-prompt G2), total ~1.5-2 h.

Per C cell, run against the live server:

```
uv run python scripts/g1_residency_probe.py --base-url http://127.0.0.1:8080 --label SPEC004-<cell>
```

For C0 and C1 also capture the `-lv 4` buffer ledger via
`scripts/load_breakdown.ps1` to confirm the fitter reserve actually shrank
(that is the mechanism C1 claims to pull).

For the L5 cell, after the residency probe, run the quality gates:

```
uv run python colab/run_spec003_gates.py   # defaults: max_tokens 2048, timeout 180 s
```

Prompts: `colab/data/heldout_pi_smoke_20_seed6700.jsonl`, grader identical to
the night run and SPEC003-G2-32K-MAXTOK. Comparison baselines, both sealed:
shipped build G2 = 14/20 = 70.0% at 32K (mt 2048 and mt 4096 agree);
L3 core-down rung died at 6/20; probe86 min-fit died at 3/20.

# Gates (frozen before the run)

- **G1, all cells**: incremental shared growth during the 30K fill
  <= 0.15 GiB (6700XT ruling 2026-11-30). Peak dedicated recorded;
  <= 11.5 GiB is the reference line, not a kill switch for C cells.
- **C-cell pass**: measured saving >= 50% of the lever's prediction, and
  decode within noise of C0 (band 14-20 tok/s). Deltas, no verdict -
  6700XT judges the menu.
- **C1 flag availability**: if `llama-server --help` lacks `--fit-target`,
  C1 and the C1 part of C5 are marked `STATUS: ABORTED (flag unavailable in
  b12615)` and skipped. Failure is data; do not improvise a substitute.
- **L5 residency**: peak dedicated <= 11.5 GiB AND growth <= 0.15 GiB.
  Run this cell with the RDP session disconnected during the fill window
  (launch server + probe detached first; HANDOFF_AGY 2026-11-29 task-2
  pattern). Projected process ~10.0 GiB + up to ~2.0 GiB RDP desktop floor
  is exactly at the 11.98 GiB line - the disconnect is required, not hygiene.
- **L5 quality kill line**: G2 < 10/20 = rung dead; log it, stop L5 work.
  10-11/20 = parked pending 6700XT. >= 12/20 = live menu candidate.
- **G3 note**: the 35 tok/s engine wall is OUT OF SCOPE here (fenced off by
  SPEC-003 section 1). Decode is recorded, not chased.

# Preflight

1. No llama/llama-server/n22 process; no listener on 9931 or 8080.
2. Re-hash all three artifacts against the frontmatter values (engine,
   model_1, model_2). Record fresh values + this spec's own SHA-256 in the
   cell-0 run notes.
3. Census: close Copilot / Dropbox / Edge windows first (~100 MiB observed
   2026-11-30), then record adapter-wide + per-process dedicated before
   every cell launch.
4. `C:\llama.cpp\llama-server.exe --help` - confirm `--fit-target` exists
   (zero GPU cost). Record the exit code.
5. Launch pattern: server DETACHED via Start-Process (the SPEC003-G2
   attempt-1 parent-kill trap), unique log names per cell:
   `reports/serve_spec004_<cell>_<HHmmss>.{out,err}.log`.

# Postflight (every cell)

- Stop the server explicitly; verify 8080 closed before the next cell.
- Record exit codes for server, probe, and (L5) gate client.
- Keep every log even on failure; `git add -f` (`.gitignore` drops `*.log`).
- Never re-run a sealed cell; append `STATUS:` lines to the Result log here.

# Deliverable

`reports/JETSAM_MENU_<rundate>.md`: one ranked row per lever - MB saved
(dedicated), growth, prefill/decode delta vs C0, load time - every number
from a raw artifact, labels applied, no winner declared. The ranked menu is
the point: when the next model needs room, the levers are already priced in
measured blood instead of forum folklore.

# Traps for the runner (read before launching)

- Detached server launch, or the harness reaps it (SPEC003-G2 attempt 1).
- Unique log names per cell (attempt-1 overwrite lesson).
- PowerShell 5.1 `Set-Content -Encoding utf8` writes a BOM that breaks
  Python; use `[System.IO.File]::WriteAllText($p, $t, (New-Object Text.UTF8Encoding($false)))`.
- This host has two Vulkan adapters (6700 XT + Microsoft Remote Display
  Adapter). Trust the per-process numbers from g1_residency_probe.py, not
  raw adapter-wide aggregation (MEMORY_LEDGER correction, 172 flat samples).
- One GPU job at a time. One lever at a time. Deltas, no verdict.
- Commit only when 6700XT asks.

# Decision log

- 2026-11-29: jetsam ladder parked by 6700XT after L3 failed G2 (6/20) -
  "No further jetsam rungs - including a re-run of L5 - without an explicit
  request from the Architect."
- 2026-11-30 (OpenCode question tool, dictated replies preserved):
  - Scope: "Freeze the spec, which opencode model would you suggest to run
    the spec, i don't trust deepseek v4.1 falsh anymore Hiku maybe?" -
    spec is frozen, NOT executed; runner model selection pending 6700XT.
  - L5 release: "roll it up for thenest model too" - explicit release of
    the parked L5 rung into THIS spec's matrix. Other rungs stay parked.
  - G1 wording: selected "Incremental growth <= 0.15 GiB (Recommended)" -
    absolute-shared gate retired while `-ot` host buffers exist.
- 2026-11-30: L5 SHA-256 recorded for the first time (frontmatter), closing
  the gap left by the 11/29 crashed gate run.
- 2026-11-30: pre-freeze verification (this session): engine + model hashes
  re-verified; idle census over RDP recorded (258 MB adapter dedicated,
  router port 9931 closed, no llama process).

## Result log (append-only)

*(empty - the runner fills this, one `###` block per cell, STATUS first)*
