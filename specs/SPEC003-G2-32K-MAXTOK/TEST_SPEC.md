---
spec_id: SPEC003-G2-32K-MAXTOK
version: 1
created: 2026-11-29
author: 6700XT (approved), run by OpenCode agent
repo_root: C:/Users/6700XT/.gemini/antigravity/scratch/Inkling-6700XT
question: On the shipped Q4G32/Q2G32 build at 32K with q4_0 KV, how much of the G2 70% shortfall is token-budget truncation rather than real fidelity loss, if the generation budget is raised 2048 -> 4096?
hypothesis: PASS-side movement - the four length-truncated failures (G2-04, G2-15, G2-18, G2-19) finish and pass, moving G2 from 14/20 = 70% to 18/20 = 90%; the wrong-tool pair (G2-06, G2-09) stays failed. Falsified if the same items still end finish_reason=length, or if previously-passing items regress.
engine: llama-server
engine_exe: C:/llama.cpp/llama-server.exe
engine_sha256: 4d328c9876f66f8ee3863766ac78f5794e073497c752d6cea0e3cbe54d541b3e
build_string: 1.0.0-dev build 12615 commit a818a46f3, Clang 22.1.8 win-x64
model_1_label: Q4G32-Q2G32
model_1_path: C:/models/Inkling-2-Mini-Q4G32-Q2G32.gguf
model_1_sha256: 3666d88d70ff8465142b3efc38e05ee7e8135bfde08b79086ec372858677f0af
flags: -ngl 99 -c 32768 -np 1 -ub 512 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja
override_tensor: blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU
reps: 1
ubatch: [512]
depth: [0]
metrics: [g2_pass_pct, per_item_finish_reason, mean_decode_tps, peak_dedicated_gib]
preflight: [gpu_idle, no_listener_8080, hashes_match, vram_baseline, runner_help_ok]
postflight: [stop_server, verify_no_listener, record_exit_code]
router_exe: ""
router_args: []
router_host: 127.0.0.1
router_port: 8080
router_cwd: C:/Users/6700XT/.gemini/antigravity/scratch/Inkling-6700XT
vram_command: ""
output_dir: reports
source_1_file: reports/spec003_gates_Q4G32-Q2G32-32K-gates-q4kv.json
source_1_role: baseline
source_1_quant: Q4G32-Q2G32
source_2_file: reports/gates_32k_q4kv_20261129.txt
source_2_role: baseline
source_2_quant: Q4G32-Q2G32
---

# Question

The 2026-11-29 night run measured G2 at **14/20 = 70%** on the shipped
`Q4G32/Q2G32` build at 32K / `q4_0` KV. Four of the six failures
(`G2-04`, `G2-15`, `G2-18`, `G2-19`) ended `finish_reason=length` at
~109.7 s — the model consumed its entire 2,048-token budget mid-answer
(`reports/SPEC003_NIGHT_RUN_2026-11-29.md` section 3). The night run's own
`inferred` next step: re-run G2 with a larger budget, because half the
"regression" may be the harness cutting the model off, not the model failing.

This run executes exactly that: **one lever, `max_tokens` 2048 -> 4096.**

# Hypothesis

The four truncated items complete within 4,096 tokens and pass their
markers/tool checks, moving G2 to **18/20 = 90%**. The wrong-tool pair
(`G2-06` `powershell != write_file`, `G2-09` `powershell != edit_file`)
persists — it is real model behaviour that predates 32K (it failed at 8K
too). Falsified if the same items still end `finish_reason=length`, or if
any previously-passing item regresses.

# Matrix

Single cell. The server command is **identical** to the night-run cell-2
gate-suite server (`scripts/serve_g1_32k.ps1 -Kv q4_0`): same GGUF
(`3666d88d...`), same engine (build 12615 / `a818a46f3`), same
`SEED=6700`, same `-c 32768 -ub 512 --load-mode none -fa 1 -ot` loop-pin,
same prompts (`colab/data/heldout_pi_smoke_20_seed6700.jsonl`),
same grader (`colab/run_spec003_gates.py`).

Two client-side deviations, recorded so they cannot be mistaken for model
levers:

1. `max_tokens` 2048 -> **4096** (the lever under test).
2. The gate client's HTTP timeout 180 -> **420 s** — pure plumbing so the
   request can outlive a 4,096-token answer at ~19 tok/s (~215 s worst
   case). It cannot change model output.

Harness change, recorded: `colab/run_spec003_gates.py` previously
hardcoded `max_tokens: 2048` and `timeout=180`. Both are now CLI flags
(`--max-tokens`, `--timeout`) whose defaults reproduce the old behaviour
exactly; the report JSON records the values used. Run with
`--max-tokens 4096 --timeout 420`.

# Preflight

- No llama/llama-server/n22 process, no listener on 8080.
- `llama-server.exe` SHA-256 `4d328c98...` verified 2026-11-29 (this
  session, before spend).
- GGUF SHA-256 `3666d88d...` verified 2026-11-29 (this session, before
  spend).
- Idle VRAM baseline sampled before launch.
- `run_spec003_gates.py --help` exits 0 and shows `--max-tokens/--timeout`.

# Postflight

- Stop the server, confirm port 8080 is closed.
- Record exit codes for server and gate client.
- Leave the server log in place even on failure.

# Decision log

- 2026-11-29: spec written and frozen before the run. Runner of record is
  `colab/run_spec003_gates.py` (server-mode gates; the bench-spec-runner
  skill's `run_spec.py` builds llama-bench matrices and does not cover
  chat-completions gates). Approved by 6700XT as part of "continue with
  next round of tests" (plan-conformant step; jetsam ladder stays parked
  per `bench.spec003_jetsam_l3_l5_outcome_20261129`).

## Result log (append-only)

### Attempt 1 - ABORTED (harness timeout reaped the server wrapper)

`observed`: the server was launched through a background harness shell
capped at 600 s. The cap fired at ~14:00:27 local, took the wrapper and
`llama-server` with it, and the gate client died mid-suite on
`ConnectionResetError: [WinError 10054]`. 14 of 20 items completed first
(11 PASS); the partial console log is preserved with a `STATUS: ABORTED`
line (`reports/gates_32k_mt4096_20261129.txt`); no summary JSON was
written because the client died before the report step.

Partial-result finding worth keeping even though the attempt is void for
gate purposes: **G2-04 still ended `finish_reason=length` at
`max_tokens=4096`** - it burned the entire doubled budget thinking
without emitting a tool call. G2-12/13/14 ended `stop` and passed; decode
held at ~19 t/s (18.5-19.1), matching the night-run G3 mean.

Process fix applied for attempt 2: the server is launched **detached**
(`Start-Process`, pid 21036, logs to
`reports/serve_g1_32k_q4kv_maxtok_20261129.{out,err}.log`) so no harness
cap can parent-kill it, and it is stopped explicitly in postflight. This
is the same abort-does-not-kill-children trap the jetsam L3 run hit from
the other side on 2026-11-29 - lesson queued for the bench-spec-runner
lessons file.

### Attempt 2 - COMPLETE - HYPOTHESIS FALSIFIED

Raw: `reports/spec003_gates_Q4G32-Q2G32-32K-mt4096.json` +
`reports/gates_32k_mt4096_20261129_attempt2.txt`; server log
`reports/serve_g1_32k_q4kv_maxtok_20261129.{out,err}.log`. Server
detached pid 21036, stopped in postflight; port 8080 verified closed.
No summary JSON existed before this attempt (attempt 1 died before the
report step), so this JSON is attempt 2's alone.

`observed`:

| Gate | Night run (mt 2048) | This run (mt 4096) | Delta |
| --- | --- | --- | --- |
| G1 residency | pass (11.125 GiB adapter-wide) | **pass** (11.278 GiB peak dedicated, growth +0.006 GiB, shared growth +0.086 GiB) | same verdict |
| G2 fidelity | 14/20 = 70.0% | **14/20 = 70.0%** | **0** |
| G3 sustained tps | 19.00 | **19.07** (per-item 18.75-19.45) | +0.07 (noise) |

Identical failure set to the night run: `G2-04`, `G2-15`, `G2-18`,
`G2-19` all ended `finish_reason=length` **at max_tokens=4096** - each
consumed the entire doubled budget in thinking without completing - plus
the wrong-tool pair `G2-06` (`powershell != write_file`) and `G2-09`
(`powershell != edit_file`). Valid structured JSON tool calls: 8/10.

**Falsification, stated plainly:** the hypothesis predicted 18/20 = 90%.
Doubling the budget moved nothing. The four length failures are
budget-insensitive reasoning loops, not truncation casualties, and the
night-run `inferred` hope ("half the regression may vanish once the
model is allowed to finish a thought") is falsified by measurement.
**70.0% is this model's real G2 score at 32K on this prompt set.**

Determinism check, `observed`: attempt 2's items 01-14 reproduce
attempt 1's partial exactly (same pass/fail and same reasons, seed
6700) - the abort lost no data quality, only completion. One evidence
gap to disclose: attempt 2's server launch reused attempt 1's log
filename (`reports/serve_g1_32k_q4kv_maxtok_20261129.err.log`), so the
attempt-1 server-side log was overwritten; attempt 1's client-side log
survives untouched. Future attempts get unique log names per attempt.

`inferred` next levers (NOT tested here): all four loop items are
thinking-dominated, and the server log itself flags that this build
enables reasoning-preserve by default ("may use more tokens"). The next
single-lever test is `--no-reasoning-preserve` (or a reasoning-budget
cap) - not another token-budget raise, which this run proves inert.
The wrong-tool pair predates 32K and is model behaviour, not config.
