---
spec_id: SPEC003-G1-32K
version: 1
created: 2026-11-29
author: 6700XT (approved), run by OpenCode agent
repo_root: C:/Users/6700XT/.gemini/antigravity/scratch/Inkling-6700XT
question: At the SPEC-003 section 4 launch baseline (-c 32768, q8_0/q8_0 KV, loop-pinned -ot), does Q4G32/Q2G32 stay under 11.5 GiB dedicated VRAM with zero shared spillover while a ~30K-token context is actually resident?
hypothesis: FAIL - the 11.11 GiB file spills roughly 3 GiB of KV/compute to shared memory at 32K, mirroring the 3.17 GiB shared spill measured on the older UD-Q4_K_XL at -c 32768.
engine: llama-server
engine_exe: C:/llama.cpp/llama-server.exe
engine_sha256: 4d328c9876f66f8ee3863766ac78f5794e073497c752d6cea0e3cbe54d541b3e
build_string: 1.0.0-dev build 12615 commit a818a46f3, Clang 22.1.8 win-x64
model_1_label: Q4G32-Q2G32
model_1_path: C:/models/Inkling-2-Mini-Q4G32-Q2G32.gguf
model_1_sha256: 3666d88d70ff8465142b3efc38e05ee7e8135bfde08b79086ec372858677f0af
flags: -ngl 99 -c 32768 -np 1 -ub 512 --load-mode none -fa 1 --cache-type-k q8_0 --cache-type-v q8_0 --temp 0.0 --seed 6700 --jinja
override_tensor: blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU
reps: 1
ubatch: [512]
depth: [30000]
metrics: [peak_dedicated_gib, peak_shared_gib, prompt_per_second, predicted_per_second]
preflight: [gpu_idle, no_router_running, hashes_match, vram_baseline]
postflight: [stop_server, verify_no_listener, record_exit_code]
router_exe: ""
router_args: []
router_host: 127.0.0.1
router_port: 8080
router_cwd: C:/Users/6700XT/.gemini/antigravity/scratch/Inkling-6700XT
vram_command: ""
output_dir: reports
source_1_file: reports/spec003_gates_Q4G32-Q2G32-2048.json
source_1_role: baseline
source_1_quant: Q4G32-Q2G32
---

# Question

SPEC-003 Gate G1 was only ever measured at `-c 8192` (sealed record: 8.891 GiB
dedicated, 0.32 GiB shared). The gate text demands **0.0 GiB shared spillover at
32K**. This run answers the unmeasured half: does the file actually hold at 32K with
`q8_0` KV, and if not, how much spills?

# Hypothesis

`hypothesis` (falsifiable): the run fails, spilling ~3 GiB to shared memory. Falsified
if peak shared stays <= 0.15 GiB with a ~30K-token context resident.

# Matrix

Single cell, one lever moved against the sealed 8K record: `-c 8192 -> 32768`.

Everything else is held constant and matches the run that produced
`reports/spec003_gates_Q4G32-Q2G32-2048.json`:

- same GGUF (`3666d88d...`), same engine (build 12615 / `a818a46f3`), same `SEED=6700`
- same loop-pinned `-ot` strategy from README section 3
- `-np 1 -ub 512 --load-mode none` because the repo's section 3 finding is that mmap
  plus parallel slots stalls prompt evaluation at 32K (17.48 tok/s -> 151.88 tok/s fix)

Deliberate deviation, recorded so it cannot be mistaken for parity: the sealed run's
exact command line was **not** committed to the repo. This spec reconstructs it from
the repo README plus SPEC-003 section 4. That gap is itself a finding.

# Preflight

- `git status` clean in both repos before the run.
- No llama/llama-server/n22 process, no listener on 8080, 9931, 8100, 8099.
- `llama-server.exe` SHA-256 `4d328c98...`, reports `build 12615`.
- GGUF SHA-256 `3666d88d...` matches ENDO FACT `bench.spec003_inkling2_colab_qad_canary_20261129`.
- Idle VRAM baseline sampled before launch.

# Postflight

- Stop the server, confirm port 8080 is closed.
- Record exit codes for server and probe.
- Leave `reports/serve_g1_32k_20261129.log` in place even on failure.

# Decision log

- 2026-11-29: spec written before the run. `run_spec.py` from the bench-spec-runner
  skill builds `llama-bench` matrices and does not cover server-mode residency, so
  `scripts/g1_residency_probe.py` is the runner of record. It emits the raw JSON +
  2-second CSV, records model/engine hashes and the exact command, and applies the
  same 11.5 GiB / 0.15 GiB thresholds as `colab/run_spec003_gates.py`.

## Result log (append-only)

### Cell 1 - `q8_0` KV at 32K (SPEC-003 gate configuration) - FAIL

Raw: `reports/spec003_G1_residency_Q4G32-Q2G32-32K.json` + `.csv` (158 samples).
`observed`: peak dedicated **11.681 GiB** (limit 11.5), peak shared **5.193 GiB**
(limit 0.15). 30,017-token context genuinely resident, 32 tokens decoded,
`predicted_per_second` 16.23, `prompt_per_second` 79.21, wall 381.1 s.

Two sub-measurements matter more than the headline:

- **The card is already full before the prompt arrives.** First post-load sample:
  11.621 GiB dedicated / 3.731 GiB shared. So `-c 32768` + `q8_0` KV + the 11.11 GiB
  file is over the line at load, not pushed over by the fill.
- **The fill adds ~1.46 GiB of shared.** Shared goes 3.731 -> 5.193 GiB and plateaus
  there. Dedicated fluctuates 8.391-11.681 GiB during the run (adapter-wide counter,
  so desktop/other adapters move it), ending at 10.166 GiB.

Protocol caveat found during the run (`observed`, worth a ruling): the sealed 8K gate
recorded `0.32 GiB` peak shared while `-ot` was supposedly offloading 8.31 GiB of outer
experts to DDR4. Vulkan host buffers for offloaded tensors are reported by Windows as
*Shared GPU memory*, so a 0.32 GiB reading is not consistent with `-ot` being live.
Either the sealed run did not apply `-ot`, or the counter did not see the host buffers.
**G1 as written cannot distinguish designed host offload from WDDM spillover**, so a
"0.0 GiB shared" gate is not measurable while `-ot` is in the configuration.

### Cell 2 - `q4_0` KV at 32K (repo baseline KV type) - FAIL on the literal gate, PASS on the real question

Raw: `reports/spec003_G1_residency_Q4G32-Q2G32-32K-q4kv.json` + `.csv` (159 samples).
Same file, same engine, same `-ot`, one lever changed: KV `q8_0 -> q4_0`.

`observed`: peak dedicated **11.366 GiB** (inside the 11.5 limit), peak shared
**3.771 GiB**. Shared started at 3.724 GiB after load and grew by **0.047 GiB** across
the full 30,017-token fill. Decode 16.35 tok/s, prefill 79.22 tok/s, wall 381.0 s.

### Cell comparison (same everything except KV type)

| Metric | `q8_0` | `q4_0` | Delta |
| --- | --- | --- | --- |
| peak dedicated GiB | 11.681 | 11.366 | **-0.315** |
| peak shared GiB | 5.193 | 3.771 | **-1.422** |
| shared growth during fill | +1.462 | **+0.047** | -1.415 |
| decode tok/s | 16.23 | 16.35 | +0.12 (noise) |
| prefill tok/s | 79.21 | 79.22 | 0.00 |

`observed` conclusions:

1. **KV type alone decides 32K residency on this card.** `q8_0` sits over the 11.5 GiB
   line at load and then grows another 1.46 GiB of shared during the fill. `q4_0` sits
   under the line and grows 47 MiB - effectively nothing.
2. **The cost is unmeasurable.** 0.12 tok/s of decode, which is inside the run-to-run
   noise seen elsewhere in this repo, and identical prefill.
3. **The literal G1 text still fails on `q4_0`** for one reason only: the 3.72 GiB of
   shared memory present immediately after load is Vulkan **host buffers for the `-ot`
   offloaded outer experts**, which Windows reports in the same `Shared Usage` counter
   as WDDM spill. It is designed behaviour, present at `q8_0` too, and it does not grow.

`inferred` consequence for SPEC-003: **the <=9.8 GiB trim is not required to clear
residency at 32K** - changing KV to `q4_0` does it, at no measurable speed cost. The
trim remains the lever only if the gate must be read literally as "absolute shared
GiB == 0", which cannot be satisfied while `-ot` offload is in use.

### Gate-suite run at 32K (`q4_0` server, live during the run)

`colab/run_spec003_gates.py --label Q4G32-Q2G32-32K-gates-q4kv` ran against the same
server. Raw: `reports/gates_32k_q4kv_20261129.txt` and
`reports/spec003_gates_Q4G32-Q2G32-32K-gates-q4kv.json`.

`observed`:
- G1 (adapter-wide, sampled before each prompt): peak `11.125 GiB` dedicated, `4.029 GiB` shared.
- G2: `14/20` = `70.0%`. Failures: `G2-04`, `G2-15`, `G2-18`, `G2-19` all ended
  `finish_reason=length` at ~`109.7 s` (2,048 tokens consumed), plus `G2-06` and `G2-09`
  choosing `powershell` instead of `write_file` / `edit_file` - the same pair that failed at 8K.
  Valid structured JSON tool calls: `8/10`.
- G3: mean `19.00 tok/s` against a `35` target.

Comparison caveat: this suite changed **two** levers against the sealed 8K run
(context `8192 -> 32768` *and* KV `q8_0 -> q4_0`), so the `70%` vs `80%` delta is not
attributable to depth alone.

Full write-up: `reports/SPEC003_NIGHT_RUN_2026-11-29.md`.



