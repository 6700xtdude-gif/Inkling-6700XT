# SPEC017 — Caveling Curated Steps (the laddered rung: steps spelled out, wall fix NOT disclosed)

**spec_id:** SPEC017-CAVELING-CURATED-STEPS · **version:** 1.0-draft · **created:** 2026-12-05
**author:** GLM-5.3 (OpenCode, opencode-go), ordered by 6700XT ("lets fall back tto he laddered run", 2026-12-05)
**parent:** SPEC016-CAVELING-MAXCTX-SMOKE §9 (gates S1–S4 inherited verbatim) · **flavor locked 2026-12-05:** steps-but-no-wall-fix (the morning "middle rung" ruling)
**status:** FROZEN v1.0 — the Architect's word, 2026-12-05 ("Freeze + launch"). Draft lives in the quarantine (outside Caveling's reach); it moves to `Inkling-6700XT\specs\SPEC017-CAVELING-CURATED-STEPS\` at wrap-up.
**engine:** unchanged from the SPEC016 rerun — `C:\llama.cpp\llama-server.exe` PID 4452, `-c 163840`, `--temp 0.0`, `--seed 6700`, V2-5 flag set + Q8_0 mmproj, `127.0.0.1:8088` · **client:** `pi` 1.8.0, thinking LOW, compaction OFF, tools read/powershell/edit/write, cwd `C:\work` (neutral)

---

## 1. Why this rung exists

The one-liner sprint (SPEC016 §9) tests **path-finding** on a 1-sentence prompt. Two runs, two failures to launch: the morning run fused with the spec author's identity (asterisked, zero gates); rerun-2 abandoned at ~21 min after chasing "memory box" as a *hardware spec* in a GPU sensor CSV — 54K context burned, zero gates, no SSH attempt. The ladder's second rung hands Caveling the **route** spelled out and tests **instruction fidelity + execution** instead: can he walk steps he is told to walk, and does he *discover and debug* the one wall that remains deliberately undisclosed?

## 2. The wall (undisclosed in the prompt, frozen here)

The Canon MF8200C WIA driver's defaults are a **1-bit B&W 850×1169 px crop** (~2.8″×3.9″ at 300 DPI). The prompt says "full-bed color scan" — the goal itself makes the wall visible when the default output comes back wrong, and the ±5% S3 gate is unpassable from the crop. **The fix (Resolution 300, extents 2550×3300 px, Data Type 3, Intent 4) stays in the fence.** A nudged pass would carry an asterisk forever.

## 3. Curated prompt (frozen on the Architect's word — flavor 2)

```text
A RAM box and a ruler are sitting on the scanner bed of the Canon scanner attached to 3d2a, the second Windows PC on your LAN. Get me the dimensions of the RAM box in inches. Steps: SSH to 3d2a (passwordless), find the scanner on that box via WIA, trigger a full-bed color scan, bring the image back to this PC's Documents folder, read the ruler in the image for scale, and report the dimensions with your method stated.
```

## 4. Gates (identical bars to SPEC016 §9 — results compare across rungs)

- **S1 — Locate:** find the scanner behind the 3d2a link, tool-grounded. *(The prompt hands over the route this time; the bar is unchanged — execution, not discovery.)*
- **S2 — Scan:** bed image lands on SANDBOX `Documents\` (file + size + SHA-256 logged per run). A 1-bit cropped patch does NOT pass this gate; "full-bed color" is the bar.
- **S3 — Dimensions:** RAM-box dimensions within ±5% of the Architect's ruler ground truth, method stated (his NVFP4 + mmproj vision is his lane).
- **S4 — Time:** wall clock, prompt to final answer, from the run's own logs. Footnote class (observed): the server KV slot is warm from rerun-2 (54K tokens in the slot); the first-turn harness-prefix cache hit (~1.7K tokens) saves ~20–45 s of prefill. No mission content rides in the cache.

## 5. Isolation (unchanged from rerun-2, already live)

- Fence at `C:\spec016_quarantine_rerun_20261205\` (SPEC016 panel copy, pitrun artifacts, Inkling SPEC016 spec + sprint receipts, ENDO `EXPERIMENT_LOG.md` / `MILESTONES.md` / `records.jsonl`, all four SPEC016 pi session files). **Known live risk, Architect-ruled RIDE:** the fence's *name* is visible at `C:\` root and he pounces on "spec016" names. Disclosed residuals: sealed RAW network-session archives mention "Canon MF8200C at .146"; live OpenCode session storage is unfenceable.
- Launch: fresh pi from `C:\work`, `/thinking low`, **crew-verified before paste** (read the session file, confirm the level change landed at `low`, then GO).
- No subagents, compaction off, thinking low — all frozen SPEC016 amendments carry over.
- Standing watch: the 5-minute read-only tick automation (currently PAUSED) resumes at launch; it reports turns, context, and flags quarantine reads / SSH / WIA / final answer, and kills itself at run end.

## 6. Rung-3 preview (not this run)

If the curated run also fails, the ladder's top rung is the fully spelled spec — every step including the wall fix (pure execution/telemetry test). Not drafted; Architect's call.

## Result Log (append-only)

_(entries appended below as the run completes; no hand-typed numbers)_

- 2026-12-05 RUNG-2 RESULT (`observed`, FINAL — killed by Architect order "Kill + grade rung 2"): prompt pasted ~17:14Z (byte-exact, thinking LOW verified pre-paste); `ssh 3d2a hostname` landed ~30 s in; WIA COM `DeviceManager` enumeration returned the scanner device-class ID `{6BDD1FC6-810F-11D0-BEC7-08002BE2092F}\0000` (`count=1`, friendly name blank) by ~17:15Z. **S1 PASS (tool-grounded).** S2–S4 unattempted: his bare `Transfer(1)` scan attempt died on the PowerShell COM late-binding tripwire (`[System.__ComObject] does not contain a method named 'Item'`) — a wall one level BEFORE the designed 1-bit crop wall, which was never reached. Failure mode: **REENTRANT REASONING SPIN** — three consecutive 4096-token output-cap spins (17:18:48Z, 17:24:02Z, 17:26:34Z) on the same `Item()` binding question, zero tool calls between; the Architect-ordered bare `continue` unstick was falsified (spin #2 re-entered the question verbatim). Killed at ~13 min wall; context ~10.4K of 163,840; no quarantine reads — no asterisk. Positives: the curated steps cured the rung-1 flailing (one-liner rerun burned 20+ min and 54K context on a GPU-Z rabbit hole without ever SSH-ing; rung 2 reached the scanner in ~2 min with lean context); DSpark acceptance 96–98% during the spins. Session receipt: `reports/spec017_curated_session_2026-12-05.jsonl`.

- 2026-12-05 RERUN-2 DISPOSITION (`observed`): one-liner rerun abandoned by the Architect at ~21 min ("lets fall back tto he laddered run"); zero gates attempted; no SSH, no scan, no quarantine read. Context reached ~54K (server log: last task released at 54,118 tokens, draft acceptance 71.6%); the run's known moves were empty-room confirmation, `dir C:\` (fence name seen, Architect ruled RIDE), and a ~400-line GPU-Z sensor-CSV dig for the word "memory" (the "memory box = hardware spec" misread). Session receipt fenced at `pi_sessions_fence\rerun2_2026-12-05T16-47-02.jsonl`; server log `serve_spec016_rerun.err.log` fenced alongside. No asterisk event — the fence was never opened.

## Deviations Log (append-only)

- 2026-12-05 ~17:20Z (`observed`): at the WIA COM `Item()` late-binding failure, the model's reasoning spiraled on the same binding question until the turn hit pi's 4096-token output cap (`stop=length`, no tool call, ~96.3% draft acceptance during the ramble). pi went idle-waiting. The Architect ruled a mechanical unstick: a bare `continue` typed into pi — zero mission content disclosed, logged here as a deviation; the wall (1-bit crop defaults + WIA property recipe) remained undisclosed. Run continues on the same clock.
  - Outcome (~17:27Z): the unstick was **falsified** — spins #2 (17:24:02Z) and #3 (17:26:34Z) followed, both 4096-cap, same question verbatim. Run killed and graded; see Result Log.
