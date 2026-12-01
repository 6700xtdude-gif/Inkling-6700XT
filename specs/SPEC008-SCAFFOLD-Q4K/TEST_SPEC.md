# SPEC008 — Scaffolding Squeeze: output.head + all-Q4_K wiring, experts untouched

**spec_id:** SPEC008-SCAFFOLD-Q4K · **version:** 1.0 · **created:** 2026-12-01 (frozen before GPU)
**author:** GLM-5.3 (OpenCode, opencode-go), ordered by 6700XT
**order provenance:** 6700XT, 2026-12-01: "I'm not wiling to go q3 anything, set up the tests for th eother optimizations ... plan the orcistration sof rolling out this testing orver night and keep an eye on things, like amd driver crashes?" — plus button approvals: "Unattended overnight", "Local requantize, 0 CU", "Include fresh S0 anchor".
**runner:** claude-haiku/GPT-5.6-Luna subagent (opencode-go/gpt-5.6-luna), unattended, under GLM-5.3 parent.
**engine:** llama.cpp b12615 (`a818a46f3`), llama-server SHA-256 `4D328C98...D541B3E` (sealed record).
**seed:** 6700 everywhere. **context:** 32K, q4_0 KV, `-fa 1`, `--load-mode none`, `-ngl 99`.

---

## 1. Question

Two levers remain on the no-Q3 menu, both targeting the scaffolding (wiring), with experts untouched:

- **S1 (micro-lever):** cut ONLY `output.weight` Q6_K → Q4_K (−113.9 MiB). Is it quality-neutral?
- **S2 (recipe):** the `L2_output_only` ladder rung — `output.weight` + `token_embd` → Q4_K, attention/dense → Q4_K via trailing type (−529 MiB). Does the wiring diet hold quality when every prior "diet" death was confounded with expert cuts?
- **S3 (the prize):** the S2 file launched WITHOUT the `-ot` CPU exile (`-ub 128`): does it fit fully resident at 32K, and does it buy back the measured ~+12% decode / ~+16% prefill that the L5 anchor proved full residency delivers?

## 2. Frozen build record (all `observed`, built 2026-12-01 before GPU)

Source: `C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf`, 11,925,312,288 B (11.106 GiB), SHA-256 `3666D88D...677F0AF` (sealed).

Both files built with `C:\llama.cpp\llama-quantize.exe --allow-requantize` from the maps committed with this spec. Prediction accuracy: +15 / +11 MiB (tool's established 11–19 MiB band).

| File | Map | Built size | SHA-256 |
| --- | --- | --- | --- |
| `Inkling-2-Mini-SPEC008-S1-outq4k.gguf` | `reports/jetsam_maps/SPEC008_S1_outq4k_keepall.txt` (264 lines; exps q4_0/q2_0 same-type COPY, 9 attn families pinned q8_0, emb Q6_K kept) | 11,805,904,032 B (10.995 GiB) | `EA43EE8C0D6E9CFB71F36631995FFB00FBA04130FC449069AD03CA8C5C1A5DEF` |
| `Inkling-2-Mini-SPEC008-S2-scaffoldq4k.gguf` | `reports/jetsam_maps/L2_output_only.txt` (ladder rung: exps same-type COPY, trailing Q4_K, emb+out Q4_K) | 11,370,792,480 B (10.590 GiB) | `E5193D206CD22CBF9B114A23705257D64653FFF4AD51D96231D5EBD90E931D2C` |

**Inventory diff vs shipped (verified, chain-of-custody):**

| Family | Shipped | S1 | S2 |
| --- | --- | --- | --- |
| `output.weight` | Q6_K | **Q4_K** | **Q4_K** |
| `token_embd.weight` | Q6_K | Q6_K (kept) | **Q4_K** |
| attention (gate/k/v/q/rel/...) | Q8_0 | Q8_0 (kept) | Q4_K/Q6_K (tool rule mix, as priced) |
| `ffn_*_exps` (all 24 layers) | Q4_0 core / TYPE_42 outer | **byte-identical COPY** | **byte-identical COPY** |

Dry-run evidence: S1 = exactly ONE conversion in the entire file (output.weight); S1 quant size 11,247.57 MiB vs model 11,361.44 MiB. Build logs: `reports/requant_spec008_s1_20261201.txt`, `reports/requant_spec008_s2_20261201.txt`.

**Disclosed facts:** (a) TYPE_42 (forge-custom ~2.25 bpw outer blocks, labeled q2_0) is preserved by same-type COPY — the requantize tax I feared does not exist; (b) S3 runs TYPE_42 experts on the **Vulkan** backend for the first time (CPU-only in every prior sealed run) — Vulkan kernel support for the custom type is `hypothesis`, untested; S3 load failure is a recorded abort, not a queue failure.

## 3. Cells (one GPU job at a time, in order)

All launches: absolute-path logs to `reports/`, health poll `http://127.0.0.1:8080/health` until 200 (timeout 120 s), seed 6700, `--jinja`, temp 0.0.

| Cell | Model | Launcher flags |
| --- | --- | --- |
| **S0-anchor** | shipped `3666D88D` | sealed night-run config: `-ngl 99 -c 32768 -np 1 -ub 512 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 -ot 'blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU' --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080` |
| **S1-outq4k** | `EA43EE8C` | same as S0, model path swapped |
| **S2-scaffold** | `E5193D20` | same as S0, model path swapped |
| **S3-fullres** | `E5193D20` | `-ngl 99 -c 32768 -np 1 -ub 128 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080` (NO `-ot`) |
| **S3b-fullres-ub96** (contingency ONLY if S3 G1 peak > 11.5 GiB) | `E5193D20` | same as S3 with `-ub 96` |

Battery per cell (sealed SPEC003 gates runner verbatim):
`uv run python colab/run_spec003_gates.py --base-url http://127.0.0.1:8080 --label SPEC008-<cell> --max-tokens 2048 --timeout 180`
(prompts default = held-out 20, `colab/data/heldout_pi_smoke_20_seed6700.jsonl`; seed 6700, temp 0.0 = night-run parity).

## 4. Preflight (before S0, and re-checked before each cell)

1. Engine + all three model SHA-256 hashes re-verified (`Get-FileHash`).
2. GPU idle: no `llama-server`/`llama-bench` processes; kill any strays before S0 only (none expected).
3. Event-log baseline: `Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddHours(-1)} -ErrorAction SilentlyContinue` — record count.

## 5. Watch conditions + crash protocol (frozen; supersedes the 2026-11-30 "no unattended night runs" watch condition by explicit 6700XT order)

Between every cell (after server stop, before next launch):
`Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddMinutes(-20)} -ErrorAction SilentlyContinue | Select-Object TimeCreated, Id, ProviderName`

- **TRIP:** any `atieclxx` / `amdkmda` / `amd` provider fault (Event 1000/1001), any 6008 bugcheck, any WHEA display event, OR llama-server dies mid-battery with a non-empty `.err.log`.
- **On trip:** kill any llama-server process, HALT THE QUEUE, append `STATUS: ABORTED` + raw event lines + timestamps to this file's Result log, make NO further GPU attempts, NO auto-retry, NO DDU (that runbook requires 6700XT at the wheel). Independent 30-min sweep automation also logs to `reports/spec008_watch_20261201.log`.
- Expected-fail carve-out: S3 load failure due to TYPE_42/Vulkan (hypothesis §2b) aborts S3 ONLY; S0–S2 data stands.

## 6. Criteria (deltas, no verdicts — 6700XT judges over coffee)

- **S1 vs S0:** H1 = quality-neutral (G2 equal to S0's, same failure set). H0 = regression.
- **S2 vs S0:** H1 = scaffolding diet holds (G2 ≥ S0, no new failures outside S0's set). H0 = collapse (precedent: every expert-touching diet died at 3–6/20; scaffolding-only has never been isolated).
- **S3 vs S0/S2:** G1 measured vs the 11.5 GiB project line (predicted ~11.62 GiB process at `-ub 128` — marginal by design; `inferred` from the JETSAM budget: file 10.59 + overhead 1.034). G3 decode vs S0 anchor — expected +10–12% per the L5 full-residency trade line (the `-ot` exile costs ~1.9 t/s decode / ~10.8 t/s prefill, measured 2026-11-30). G3's 35 t/s target is out of scope for this spec.
- Comparisons are ONLY valid within this battery (same night, same flags, same harness). The SPEC007 reasoning stack stays OUT (one lever at a time).

## 7. Runner hard limits (Luna)

- Read-only outside these writes: gates JSONs to `reports/`, serve logs to `reports/`, watch lines to `reports/spec008_watch_20261201.log`, result-log appends to THIS file.
- NO commits, NO pushes, NO README/FACTS/DIGEST/memory writes, no new scripts, no quantize runs, no downloads. Seal = files on disk; morning review by GLM-5.3 + 6700XT.
- Absolute paths everywhere (Start-Process relative redirect into a missing dir silently discards output — sealed lesson 2026-11-30).

## Result log (append-only)

_(entries appended below as cells complete; no hand-typed numbers)_

## Deviations log (append-only)

_(none at freeze)_

- PREFLIGHT observed 2026-12-01: model hashes and engine hash matched frozen record; GPU process check empty; System/Application Level 1/2 baseline count = 0.
- S0-anchor — STATUS: ABORTED (observed 2026-12-01). Launch PID 9992 exited before health because the invoking command malformed the frozen -ot argument (raw stderr: error: invalid argument: blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU). No battery ran; no gates JSON exists for S0. Serve logs: reports/serve_spec008_S0-anchor_20261201_*.out.log and .err.log (exact timestamp from launch command). Queue halted per section 5/section 7; S1, S2, S3, S3b not run. Event sweep after abort: none
- Deviation: runner command implementation error in S0 launch; frozen queue was not relaunched after health failure.

- 2026-12-01 (GLM-5.3, night watch): encoding repair - the S0 abort entry above was appended in a non-UTF-8 codepage (em-dash and section marks arrived as mojibake); mojibake replaced with plain ASCII equivalents, entry content unchanged.
- 2026-12-01 (GLM-5.3, night watch): S0 abort root cause = Start-Process array-join mangles the frozen -ot regex; the sealed script's backtick & call-operator form passes it correctly. Fix: parent wrote scripts/serve_spec008.ps1 (parameterized wrapper over the sealed flag set, absolute-path logs) and PRETEST-verified it on the shipped model before relaunch: health OK in 8 s, clean stop, GPU released, zero battery time spent. Queue resumed per 6700XT's standing overnight order ("you have teh night watch sailor"); frozen cells and flags unchanged - execution mechanics only. 6700XT note: haiku fallback authorized, runner's choice; luna retained.- S0-anchor - STATUS: COMPLETE - launch 2026-12-01 01:53:52, battery 2026-12-01 01:53:57 to 02:10:08, PID 10596, exit 0, G2 14/20, failed IDs G2-04 G2-06 G2-09 G2-15 G2-18 G2-19, G1 peak dedicated 11.271 GiB, G3 mean decode 17.22 t/s, logs reports/serve_spec008_S0-anchor_20261201_015352.out.log and reports/serve_spec008_S0-anchor_20261201_015352.err.log, event sweep 0.
- S1-outq4k - STATUS: COMPLETE - launch 2026-12-01 02:10:25, battery 2026-12-01 02:10:30 to 02:31:22, PID 13044, exit 0, G2 11/20, failed IDs G2-04 G2-06 G2-07 G2-08 G2-09 G2-15 G2-16 G2-18 G2-19, G1 peak dedicated 11.159 GiB, G3 mean decode 17.19 t/s, logs reports/serve_spec008_S1-outq4k_20261201_021025.out.log and reports/serve_spec008_S1-outq4k_20261201_021025.err.log, event sweep 0.
- S2-scaffold - STATUS: COMPLETE - launch 2026-12-01 02:31:37, battery 2026-12-01 02:31:43 to 02:53:15, PID 14720, exit 0, G2 10/20, failed IDs G2-04 G2-06 G2-08 G2-09 G2-12 G2-14 G2-15 G2-16 G2-18 G2-19, G1 peak dedicated 10.864 GiB, G3 mean decode 17.48 t/s, logs reports/serve_spec008_S2-scaffold_20261201_023137.out.log and reports/serve_spec008_S2-scaffold_20261201_023137.err.log, event sweep 0.
- S3-fullres - STATUS: ABORTED - health failed, PID 5924, raw error follows in , event count 0. S3b skipped.
- S3-fullres - STATUS: ABORTED - wrapper parameter binding failed before llama-server launch: Cannot process argument transformation on parameter Ot; cannot convert string False to Boolean. PID 5924 exited; no serve log or gates JSON was created. Raw error observed: Cannot process argument transformation on parameter Ot. Event sweep count 0. S3b skipped.
- Deviation - the prescribed Start-Process argument -Ot False is incompatible with the wrapper declaration [bool]$Ot in Windows PowerShell; no script edit or retry was made under the no-relaunch rule.
- 2026-12-01 - Parent fix ca8caeb changed serve_spec008.ps1 Ot parameter to string parsing; PRETEST verified S3 no-ot path health in 5 s on the S2 file. Execution resumed with frozen S3 flags and no cell changes.
- S3-fullres - STATUS: COMPLETE - launch 2026-12-01 02:57:39, battery 2026-12-01 02:57:44 to 03:14:14, PID 10008, exit 0, G2 13/20, failed IDs G2-04 G2-06 G2-09 G2-15 G2-16 G2-18 G2-19, G1 peak dedicated 11.482 GiB, G3 mean decode 19.37 t/s, logs reports/serve_spec008_S3-fullres_20261201_025739.out.log and reports/serve_spec008_S3-fullres_20261201_025739.err.log, event sweep 0. S3b not run because G1 peak was not greater than 11.5 GiB.
