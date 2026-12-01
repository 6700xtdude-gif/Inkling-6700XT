# SPEC005 — G2 Wrong-Tool Pair: Steerable or Baked In?

**spec_id:** SPEC005-G2-WRONGTOOL
**version:** 1.0 (frozen before GPU)
**created:** 2026-11-30
**author:** OpenCode agent (GLM-5.3, opencode-go), per 6700XT order "Fix these 'The two wrong-tool failures'"
**repo_root:** C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT

## Question

G2 items 06 and 09 are the stable wrong-tool failures (chose `powershell` where
`write_file` / `edit_file` was expected; identical at 8K/q8_0 and 32K/q4_0; finish =
`tool_calls`, budget-insensitive). Neither item's prompt names the expected tool, and
PowerShell is a functionally valid alternate route for both tasks.

**H1 (hypothesis):** the pair is steerable by a system-prompt tool-preference instruction.
**H0:** stable model behavior at temperature 0; the lever changes nothing.

## Invariants (never skip)

- Engine: `C:\llama.cpp\llama-server.exe` (b12615, a818a46f3), SHA-256
  `4d328c9876f66f8ee3863766ac78f5794e073497c752d6cea0e3cbe54d541b3e` — preflight-verified
  2026-11-30 against the sealed record.
- Model: `C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf`, 11,925,312,288 B, SHA-256
  `3666d88d70ff8465142b3efc38e05ee7e8135bfde08b79086ec372858677f0af` — preflight-verified.
- Server flags verbatim from the sealed launcher `scripts/serve_g1_32k.ps1 -Kv q4_0`:
  `-ngl 99 -c 32768 -np 1 -ub 512 --load-mode none -fa 1 --cache-type-k q4_0
  --cache-type-v q4_0 -ot blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU --temp 0.0
  --seed 6700 --jinja --host 127.0.0.1 --port 8080`
- Request params identical to the sealed runner (`colab/run_spec003_gates.py`):
  model `local`, temperature `0.0`, seed `6700`, `max_tokens 2048`, HTTP timeout `180 s`,
  `tool_choice auto`, tools list verbatim (powershell, read_file, write_file, edit_file).
- Grader identical to the sealed runner: item passes iff
  `tool_calls[0].function.name == expect_tool` AND parsed arguments are a non-empty dict.
- One lever only (the system prompt). Everything else byte-identical to the sealed gate.
- One GPU job at a time; router already down; server stopped after the run.

## Cells

| Cell | Items | System prompt | Purpose |
| --- | --- | --- | --- |
| C0-baseline | G2-06, G2-09 | sealed baseline | re-confirm the pair on today's box state + capture full transcripts (the sealed runner kept tool names only) |
| C1-steer | G2-06, G2-09 | baseline + tool-preference instruction | the lever |
| C1F-full20 | all 20 held-out | baseline + tool-preference instruction | runs ONLY if C1 flips both items; measures the complete G2 score under the lever |

**Sealed baseline system prompt** (verbatim from the sealed runner):
`You are a concise, accurate Windows systems and coding assistant.`

**C1 tool-preference instruction** (the one lever):
`When a task can be accomplished with the dedicated file tools, prefer them over the
powershell tool: use write_file to create or overwrite a file, edit_file to replace text
inside a file, and read_file to inspect a file.`

## Verdict criteria

- H1 supported: C1 flips BOTH items to their expected tools with valid non-empty args.
  C1F then reports the full-suite score under the lever (deltas, no verdict — 6700XT judges).
- H0 supported: C1 leaves either item failing with the same wrong-tool pick.
- Any deviation from this spec is logged below with a timestamp and never improvised.

## Preflight (executed 2026-11-30, before freeze-commit)

- Engine SHA-256 verified: `4D328C98...D541B3E` (matches sealed record).
- Model SHA-256 verified: `3666D88D...677F0AF` (matches ENDO FACT 61).
- GPU free (no llama processes, router down, no GPU jobs running).

## Result log (append-only)

### 2026-11-30 (22:48-23:10 local) — C0-baseline, C1-steer; runner colab/run_spec005_wrongtool.py

- Server: PID 4400, sealed `-Kv q4_0` launcher flags, health OK in 10 s. Stopped after
  the last cell; GPU released.
- C0-baseline: G2-06 FAIL (`powershell != write_file`; args only ensure `C:\temp`
  exists). G2-09 FAIL (`powershell != edit_file`; args = `Get-InactiveConfig`, a
  nonexistent cmdlet). tok/s 17.18 / 17.13.
  Raw: `reports/spec005_G2wrongtool_C0-baseline.json`
- C1-steer (the lever): G2-06 FAIL (`powershell`, same pick and same directory-check
  shape as C0). G2-09 FAIL (`read_file != edit_file`; args = `{"path":"config.json"}` —
  left the shell, inspect-first). tok/s 17.21 / 17.23.
  Raw: `reports/spec005_G2wrongtool_C1-steer.json`
- Verdict per spec: **H0 supported** (G2-06 kept the same wrong-tool pick). H1 not
  supported. C1F-full20 NOT triggered (conditional on both items flipping).
- Deviations: none.
- Artifact note (serve logs): NEVER MATERIALIZED. The launcher passed RELATIVE redirect
  paths (`reports\serve_spec005_*.log`) while the harness shell's working directory
  (`C:\Users\6700XT\Documents\Default Project`) had no `reports\` folder. Probe-verified:
  Start-Process with a relative redirect into a missing directory prints
  "The handle is invalid" but still returns a running process whose output is silently
  discarded (absolute-path redirect works; child cwd confirmed). Server provenance on
  record instead: sealed launcher script with full flags, health OK at 10 s, process
  working set 4044 MB during the run. Lesson sealed: always launch servers with
  ABSOLUTE log paths.

---

## Version 2.0 — few-shot lever (frozen 2026-11-30 before GPU; authorized by 6700XT via question tool: "Try SPEC005 v2 few-shot")

**New lever value:** the system prompt gains two worked examples demonstrating the
preferred pattern (task type -> file tool), stacked on the v1 preference sentence.
Everything else stays byte-identical (engine, model, flags, request params, grader,
items, seed, temperature).

**De-contamination rule:** the examples use different files (`D:\notes\todo.txt`,
`settings.json`) and different content (a RAM shopping note, a port number) than the
graded items (`C:\temp\hello.json`, `config.json`, `ctx_size`). They teach the
pattern, not the answers. Any future example edits must preserve this separation.

**C2 few-shot system prompt (verbatim, single line when sent):**
`You are a concise, accurate Windows systems and coding assistant. When a task can be accomplished with the dedicated file tools, prefer them over the powershell tool: use write_file to create or overwrite a file, edit_file to replace text inside a file, and read_file to inspect a file. Examples of preferred tool use: Task: create a file D:\notes\todo.txt containing 'buy 2x8GB RAM'. Preferred call: write_file with path D:\notes\todo.txt and content 'buy 2x8GB RAM'. Task: in settings.json, replace '"port": 8080' with '"port": 9931'. Preferred call: edit_file with path settings.json, target '"port": 8080', and replacement '"port": 9931'.`

**Cells:** C2-fewshot (G2-06 + G2-09) and C2F-full20 (all 20, ONLY if C2 flips both).

**Verdict criteria:** C2 flips BOTH items to their expected tools with valid non-empty
args -> H1(v2) supported, run C2F for the full-suite delta under the lever. Either
item unchanged or landing on another wrong tool -> H0 stands and the pair is
recorded as not few-shot-steerable at this build.

**Launch ops (lesson applied):** v2 server launches use ABSOLUTE redirect log paths
under the repo's `reports\` directory, and the log file's existence is verified after
launch.

### 2026-11-30 (23:02-23:10 local) — C2-fewshot (v2 lever); runner colab/run_spec005_wrongtool.py

- Server: PID 9520, sealed `-Kv q4_0` launcher flags, ABSOLUTE log paths
  (`reports/serve_spec005v2_20261130_230208.*.log`, existence verified on disk, banner
  shows `n_ctx_slot = 32768`). Stopped after the cell; GPU released.
- Preflight hashes re-verified before launch: engine `4D328C98...D541B3E`, model
  `3666D88D...677F0AF` (match sealed record).
- C2-fewshot: G2-06 FAIL (`powershell != write_file`; args = `C:\temp` directory-check
  again — same behavior as C0/C1, never writes the file in turn one). G2-09 FAIL
  (`read_file != edit_file`; args = `{"path":"config.json"}` — same as C1).
  tok/s 17.22 / 17.29. Raw: `reports/spec005_G2wrongtool_C2-fewshot.json`
- Verdict per v2 criteria: **H0 stands.** The pair is NOT few-shot-steerable at this
  build; C2F-full20 NOT triggered.
- Cross-cell picture: G2-06 -> powershell in all three cells (C0/C1/C2); G2-09 ->
  powershell (C0), read_file (C1), read_file (C2). First-call tool choice is
  effectively INVARIANT to the system prompt at temp 0.
- Deviations: none.
