# Handoff Brief — SPEC-003 / Inkling-2-Mini (for AGY)

**Date:** 2026-11-29 · **Operator:** 6700XT · **Machine:** SANDBOX (Ryzen 5 5600, 64 GB DDR4, RX 6700 XT 12 GB, Windows 11 native)
**Repos:** `Inkling-6700XT` (main `92a0e66`), `endo` (main `2c4d544`), `rx6700xt-bench-dashboard` (local `0481664`, unpushed)
**Contract:** `endo/AGENTS.MD` + `~/.gemini/config/rules/GEMINI.md`. Evidence labels are mandatory: `observed` / `documented` / `inferred` / `hypothesis`.

---

## 1. The big picture

Goal: run **Inkling-2-Mini** (26.4 B total, 3.4 B active, 24 layers with a 3x looped core 6-17) on a **12 GB RX 6700 XT** at 32K context, in `llama.cpp` Vulkan, fast enough to be a daily `pi` agent.

Two gates are open:

| Gate | Target | Current best |
| --- | --- | --- |
| G1 residency | all in VRAM, no spill @ 32K | solved for the 11.11 GiB file by `q4_0` KV (`+0.047 GiB` growth) |
| G2 tool/code | >= 95% of 20 held-out prompts | 70-80% (4 of 6 failures are token-budget truncation) |
| G3 decode | >= 35 tok/s | 19.00 tok/s - engine-side wall, not model size |

Working verdict: **the model is not too big, the compute buffer and KV type were the problem.**
Shrinking the file is now about *fitting entirely* (dropping `-ot`), not about fixing a leak.

## 2. What was measured this session (all `observed`, all with raw artifacts)

Engine `llama.cpp 1.0.0-dev build 12615 (a818a46f3)`; `llama-server.exe` SHA-256 `4d328c98...`;
file `Inkling-2-Mini-Q4G32-Q2G32.gguf` 11.11 GiB SHA-256 `3666d88d...`; seed 6700 everywhere.

**G1 at 32K** (`reports/SPEC003_NIGHT_RUN_2026-11-29.md`)
- `q8_0` KV: peak dedicated 11.681 GiB, shared grew **+1.462 GiB** during a 30K fill. Fail.
- `q4_0` KV: peak dedicated **11.366 GiB**, shared grew **+0.047 GiB**. Decode 16.35 tok/s, prefill 79.2.
- Conclusion: **KV type alone decides 32K residency.** The <=9.8 GiB re-forge is not required to clear G1.

**Memory ledger** (`reports/MEMORY_LEDGER_2026-11-29.md`) — from `llama.cpp -lv 4`, not counters:
- Vulkan0 model 7,718.61 MiB + Vulkan_Host 3,642.83 MiB (`-ot` offload) + KV 355.5 + **compute 3,391.31** at `ub 512`.
- Compute buffer is the swing lever: **3,405 -> 1,752 -> 857 MiB** at `ub 512 / 256 / 128`.
- Without `-ot` at `ub 512` llama.cpp asks for **14.42 GiB** on a 12 GiB card; WDDM silently backs it with system RAM. That is the "memory moving".
- RDP desktop baseline with **no model loaded**: 1.976 GiB dedicated, 4.155 GiB shared.

**G1 metric defect** (needs a 6700XT ruling)
Windows counts the Vulkan *host* buffers for `-ot`-offloaded experts in the same
`GPU Adapter Memory -> Shared Usage` counter as real WDDM spill. So "0.0 GiB absolute shared"
can never pass while `-ot` is used, and an older sealed 8K record of `0.32 GiB` shared while
offloading 8.31 GiB is not self-consistent. Proposal: read G1 as **incremental growth**
(`<= 0.15 GiB`), which is measurable and honest.

**8.6 GiB min-fit probe** (`reports/PROBE86_RESULTS_2026-11-29.md`, 0 CU)
- Requantized map: core `gate_up` `q3_K`, all `down` `q2_0`, base `Q4_K`. Built 8.625 GiB, SHA `96caebcd...`.
- Memory: **zero movement** at a fully resident 30,017-token context (idle == peak == 11.641 GiB dedicated).
- Speed: 18.54 tok/s decode at 30K (+13%), 63.6 tok/s prefill (`ub 128` tax).
- **Quality: 3/20 (15%), rejected.** `finish_reason` histogram `length=13, tool_calls=3, stop=4` - degeneration.

**Hard structural constraint**
`ffn_down_exps` is `[1152, 2304, 128]`; 1152 is not divisible by 256, so `q3_K` / `q4_K` /
`q2_K` all silently fall back to `q4_0`. The core `down` projection is stuck at `q4_0` (4.5 bpw)
or a 32-block 2-bit type. There is no 3-bit middle ground. Verified in
`llama_tensor_get_type` output.

## 3. State of the code

- `colab/spec003_forge.py` now takes `--profile {current,minfit,trim}` (default `current`, so
  nothing shipped changed).
  - `trim` = core `gate_up` `q3_K`, core `down` `q4_0`, outer `q2_0`, embeddings `Q4_K` base `Q4_K`.
  - Dry-run on real weights: **9,799.86 MiB (3.15 BPW), no fallbacks** (`reports/tensor_types_trim_q3core.txt`).
  - QAD fake-quant bits and export types agree: `3 -> q3_K`, `4 -> q4_0`, `2 -> q2_0`.
- `colab/SPEC003_Inkling2_Colab_QAD.ipynb` is a 1-cell launcher with `MODE` and `PROFILE` switches.
- `scripts/g1_residency_probe.py` is the server-mode runner of record (JSON + 2 s VRAM CSV, hashes, exact command).
  `scripts/load_breakdown.ps1` captures the `-lv 4` buffer ledger.
- Dashboard: `public/troglodyte.html` has a **Load VRAM CSV** panel (dedicated + shared vs the
  11.5 GiB line, PASS/FAIL). Read the survey facts before touching anything else there.

## 4. Next tasks, in order

1. **Run the trim forge on Colab.** Upload `colab/spec003_forge.py` and
   `colab/SPEC003_Inkling2_Colab_QAD.ipynb` to `Gemini_Research_Bridge/` (replacing old copies;
   `calibration_corpus_seed6700.jsonl` must also be there). Canary first (~1.5 CU), then
   `MODE="--full"` (~17 CU). Download `Inkling-2-Mini-Trim-Q3G32-Q4G32.gguf` to `C:\models\`.
2. **Residency + gates on the trim file, headless.** Launch with
   `-ngl 99 -c 32768 -np 1 -ub 128 --load-mode none -fa 1 -ctk q4_0 -ctv q4_0 --jinja --seed 6700`,
   **no `-ot`**, then disconnect the RDP session so DWM releases ~1 GiB. Run
   `scripts/g1_residency_probe.py` at 30K and `colab/run_spec003_gates.py`.
   Pass criteria: shared growth `<= 0.15 GiB`, G2 `>=` the 70-80% baseline, note the tok/s.
3. **Record results** in `endo/MEMORY/FACTS.jsonl` as a candidate (`approved: false`), rebuild
   with `uv run python SCRIPTS/build_digest.py`, run `validate_harness.py` (must be 17/17), commit
   `MEMORY` + `REPORTS` together.
4. **Report the two open decisions to 6700XT:** the G1 wording (absolute vs incremental), and what
   to do about G3 (35 tok/s is not reachable by shrinking; it is engine work, which SPEC-003
   section 1 fences off until the gates pass - a circular guardrail).

## 5. Guardrails and traps

- **One GPU job at a time.** Stop any `llama-server` / router before a new measurement. No job is
  running as of this handoff; port 8080 is closed.
- **Never re-run a sealed measurement to "confirm" it.** The gate JSONs and CSVs are hashed and
  committed. Only unmeasured questions get new runs, one lever at a time, with the pass/fail
  written down before the command.
- **The `.gitignore` drops `*.log`.** Evidence logs need `git add -f`.
- **PowerShell 5.1 `Set-Content -Encoding utf8` writes a BOM** and that breaks Python. Use
  `[System.IO.File]::WriteAllText($p, $t, (New-Object System.Text.UTF8Encoding($false)))`.
- **Do not touch** `rx6700xt-bench-dashboard/data/rx6700xt_llm_bench.json` - it holds two
  uncommitted rows that belong to 6700XT.
- Colab runtime: A100 80 GB + High-RAM. Always "Disconnect and delete runtime" when done.

## 6. Where the numbers live

| Artifact | Contents |
| --- | --- |
| `reports/SPEC003_NIGHT_RUN_2026-11-29.md` | G1 at 32K, KV comparison, 32K gate suite |
| `reports/MEMORY_LEDGER_2026-11-29.md` | buffer ledger, budget math, options table |
| `reports/PROBE86_RESULTS_2026-11-29.md` | 8.6 GiB probe: fit, speed, quality collapse |
| `reports/spec003_G1_residency_*.json` + `.csv` | raw residency runs (q8_0, q4_0, probe) |
| `reports/spec003_gates_*.json` | raw gate runs (8K sealed, 32K, probe) |
| `specs/SPEC003-G1-32K/TEST_SPEC.md` | frozen spec + append-only result log |
| `endo/MEMORY/DIGEST.md` | compiled memory, 63 facts (59 approved, 1 pending this session) |
