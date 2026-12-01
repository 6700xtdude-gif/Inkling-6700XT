# SPEC005 Result — The Wrong-Tool Pair: Steerable or Baked In? (2026-11-30)

**Spec:** `SPEC005-G2-WRONGTOOL` v1.0, frozen before GPU (commit `8d442e2`)
**Order:** 6700XT, verbatim: "Fix these 'The two wrong-tool failures'"
**Engine:** `llama-server.exe` b12615 (`a818a46f3`), SHA-256 `4d328c98...` — preflight-verified
**Model:** `Inkling-2-Mini-Q4G32-Q2G32.gguf`, SHA-256 `3666d88d...` — preflight-verified
**Server:** sealed `serve_g1_32k.ps1 -Kv q4_0` flags, `-c 32768`, seed `6700`, temp `0.0`; PID 4400, health OK in 10 s, stopped after the last cell
**One lever:** a tool-preference sentence appended to the system prompt. Everything else byte-identical to the sealed SPEC003 gate runner (tools list, request params, grader).

## 1. Result

| Cell | G2-06 (expect `write_file`) | G2-09 (expect `edit_file`) | tok/s |
| --- | --- | --- | --- |
| C0-baseline | FAIL — `powershell`; args only ensure `C:\temp` exists | FAIL — `powershell`; args = `Get-InactiveConfig` (a nonexistent cmdlet) | 17.18 / 17.13 |
| C1-steer (the lever) | FAIL — `powershell`; same pick, same directory-check shape | FAIL — `read_file`; args = `{"path":"config.json"}` (moved off the shell) | 17.21 / 17.23 |

**Verdict per the spec's own criteria (`observed`):** H0 supported — G2-06 kept the same
wrong-tool pick under the lever. H1 (both items flip to expected tools) not supported.
Conditional cell C1F-full20 not triggered. Deltas, no verdict — next move is 6700XT's call.

## 2. What the transcripts actually show

- **G2-06, both cells (`observed` args, `inferred` reading):** the powershell call only
  checks/creates the `C:\temp` directory. That is step one of a plausible two-turn plan
  (make the folder, then write the file next turn) — not a completed task, and not junk
  either. The gate grades turn one.
- **G2-09 C0:** worse than wrong-tool — `Get-InactiveConfig` is not a real cmdlet.
  Wrong tool *and* a hallucinated command.
- **G2-09 C1:** the lever was heard — the model left the shell and chose inspect-first
  (`read_file config.json`) before any edit. Defensible agent behavior; the
  first-call-strict grader still fails it.

## 3. Suite context that reframes the pair

From the sealed 32K gate JSON (`observed`): the held-out suite has 10 tool_call items.
**7 expect `powershell`; the model answered 6 of them correctly and the 7th (G2-04)
failed by emitting no tool call at all — a different disease.** The suite's only other
file-tool item, G2-02 (`read_file`), passed — and its prompt literally says
"Read lines 1 to 40 of ...".

So the pair is not "the model can't use file tools." It's a **tool-selection prior**:
the model picks the right tool when the prompt names it, and defaults to `powershell`
for anything file-shaped that doesn't. One sentence of policy does not override that
prior at temperature 0.

## 4. Where this leaves Gate 2

- Wrong-tool pair: 2 of the 6 sealed failures. Not fixed by the one-lever steer; stable
  and deterministic on the plan-of-record build.
- The other 4 failures (G2-04 no-tool-call; G2-15/18/19 marker misses) remain the
  `--no-reasoning-preserve` lever's territory — still untested, bigger prize (4 points).
- Throughput note: ~17.2 tok/s here is tool-call decode (short bursts, template-heavy) —
  a different regime from G3's 19 t/s sustained-decode metric; no contradiction.

## 5. Open levers (not run tonight)

1. **Stronger steer (SPEC005 v2):** one worked example each of `write_file` and
   `edit_file` in the system prompt.
2. **Serving-side:** tools-list ordering or description tuning.
3. **Test-design change (Architect's call):** grade a short agent loop instead of
   first-call-strict — G2-09's C1 read-then-edit would be legitimate pi behavior.
4. **Accept as baked-in** at this build: G2's realistic ceiling without test changes is
   18/20.

## 6. Addendum — v2 few-shot lever (same night, authorized via question tool)

One more lever value frozen as SPEC005 v2 (`6a70ee7`): the preference sentence plus two
worked examples (de-contaminated — different files and content than the graded items,
teaching the pattern, not the answers). Server relaunched with ABSOLUTE log paths (the
sealed ops lesson — logs verified on disk this time, banner `n_ctx_slot = 32768`).

| Cell | G2-06 | G2-09 | tok/s |
| --- | --- | --- | --- |
| C2-fewshot | FAIL — `powershell`; directory-check again, never writes in turn one | FAIL — `read_file {"path":"config.json"}`, same as C1 | 17.22 / 17.29 |

**H0 stands (`observed`).** Cross-cell picture: G2-06 has picked `powershell` with a
directory-check command in all three cells; G2-09 moved once (powershell → read_file)
and stayed there. First-call tool choice is effectively **invariant to the system
prompt** at temperature 0 on this build. The pair is not fixable serving-side by
prompt levers; the remaining paths are test-design (grade a short agent loop, where
read-then-edit is legitimate) or accepting the pair as baked-in — Architect's call.

## Raw artifacts

- `reports/spec005_G2wrongtool_C0-baseline.json` — C0 transcripts + timing
- `reports/spec005_G2wrongtool_C1-steer.json` — C1 transcripts + timing
- Serve logs: NOT CAPTURED — launcher used relative redirect paths with no `reports\`
  folder at the shell cwd; probe-verified that Start-Process silently discards child
  output in that case ("The handle is invalid", process still runs, absolute paths
  work). Server provenance instead: sealed launcher script + health OK at 10 s + live
  process stats during the run (PID 4400, WS 4044 MB). Future launches must use
  absolute log paths.
- `reports/spec005_G2wrongtool_C2-fewshot.json` — C2 transcripts + timing
- `reports/serve_spec005v2_20261130_230208.out.log` / `.err.log` — v2 server banner (absolute-path lesson applied, existence verified)
- Grader + tools byte-identical to `colab/run_spec003_gates.py`

~470 words | ~2 min read
