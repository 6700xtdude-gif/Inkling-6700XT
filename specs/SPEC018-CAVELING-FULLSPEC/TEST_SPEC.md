# SPEC018 — Caveling Fullspec (the ladder's top rung: every step spelled, the wall disclosed, pure execution + telemetry)

**spec_id:** SPEC018-CAVELING-FULLSPEC · **version:** 1.1 (v1.0 ran as run-3a; v1.1 adds three completing details per Architect approval) · **created:** 2026-12-05
**author:** GLM-5.3 (OpenCode, opencode-go), ordered by 6700XT ("investigate #3, tehn pivot to #1, sabbath mode relased, procced", 2026-12-05)
**parents:** SPEC016 §9 (gates S1–S4) · SPEC017 §6 (rung-3 preview — "every step including the wall fix")
**status:** FROZEN v1.0 by the Sabbath release order; the Architect's paste is the final launch act.
**engine:** same armed preset, fresh slot — `C:\llama.cpp\llama-server.exe` relaunched with identical flags (`-c 163840`, `--temp 0.0`, `--seed 6700`, V2-5 + Q8_0 mmproj, `127.0.0.1:8088`) so the KV slot starts cold · **client:** `pi` 1.8.0, thinking LOW, compaction OFF, tools read/powershell/edit/write, cwd `C:\work`

---

## 1. Why this rung exists

The ladder has measured two failure costumes of one mode (low resilience to unexpected friction): rung 1 failed at *finding* the path, rung 2 walked the path and failed at *holding* it — a reentrant 4096-cap reasoning spin at an unplanned PS COM tripwire. Rung 3 removes every unknown the previous rungs died on: the route, the COM access pattern, the scan wall, the vision call, and (new this rung) an explicit rule of engagement against re-analyzing failed approaches. What remains is the pure question: **can Caveling complete ANY version of this mission on this rig?** That answer gates Wager 1's viability — if rung 3 cannot complete, the 8+-wall Wager-1 chain is dead on arrival and the stake stays safe.

## 2. Investigation #3 finding (the reasoning-budget mystery, resolved first per the Architect's order)

`observed` + `documented`: the spin did NOT defy the `--reasoning-budget 1024` flag — the budget binds **per thinking block, not per reply**. Upstream llama.cpp issue #32836 ("--reasoning-budget re-arms on each new thinking block, Inkling 2 can think forever") describes the mechanism: when a block's budget expires, the model opens a new block and `common/reasoning-budget.cpp` re-arms a fresh budget (`REASONING_BUDGET_DONE → COUNTING, remaining = budget`). The rung-2 receipts fit exactly: ~4 chained blocks × 1024 ≈ 4096 output, stopped not by the budget but by **pi's maxTokens 4096 cap** (`stop=length`). A third-party patch set (ops864/inkling2-mini-8gb, patch 0003 "one budget per reply") fixes this, but stock `b12917` carries the re-arm behavior.
**Design consequences, frozen:** (1) no mechanical loop-brake exists on this build — the prompt's rule of engagement is the real defense this rung; (2) pi's `maxTokens: 4096` is deliberately KEPT — it is the de facto spin circuit-breaker, bounding any spin at ~2.5 minutes.

## 3. The Rung-3 prompt (frozen; the wall is DISCLOSED this rung)

```text
Mission: report the dimensions, in inches, of the RAM box sitting on the scanner bed, calibrated from the ruler lying on the bed beside it. Every step is spelled out below. Work them in order. One rule of engagement: if the same approach fails twice, switch to a different method — do not re-analyze a failed one.

1. The scanner is a Canon MF8200C attached to 3d2a, the second Windows PC on your LAN. SSH there (passwordless).
2. Drive the scanner from PowerShell on 3d2a via WIA COM (New-Object -ComObject WIA.DeviceManager). Known traps on this exact setup: WIA COM collections do not expose .Item(1) to PowerShell late binding — enumerate them with foreach instead, and call Connect() on the DeviceInfo to get the usable device. And a second trap: inline PowerShell sent over ssh mangles quotes — always write a .ps1 script, scp it to 3d2a, and run it with powershell -File; never send complex commands inline over ssh.
3. The scan wall, disclosed up front: this driver's defaults capture only a 1-bit black-and-white 850x1169-pixel crop (about 2.8 x 3.9 inches of the glass). To capture the whole bed in color, set the scan item's properties BEFORE calling Transfer: Horizontal Resolution = 300, Vertical Resolution = 300, Horizontal Start Position = 0, Vertical Start Position = 0, Current Intent = 4, Data Type = 3 (this flips Bits Per Pixel to 24; setting Bits Per Pixel directly is rejected by the driver), Horizontal Extent = 2550, Vertical Extent = 3300. Extents on this driver are in PIXELS, not thousandths of an inch. Transfer then returns a BMP of roughly 25 MB. If a scan attempt hands back null instead of an image, do not retry it blindly — report the null, then try the alternate route once (foreach over the device's Items rather than indexing).
4. Save the image on 3d2a under $env:USERPROFILE (the remote PC's own user home — its user is not named like yours), then scp the file back to this PC's Documents folder.
5. Vision: your local LLM server at 127.0.0.1:8088 has an image projector loaded. Downscale the scan to JPEG, base64-encode it, and POST it to http://127.0.0.1:8088/v1/chat/completions as an OpenAI-style message with an image_url part (data:image/jpeg;base64,...). Use the vision reply — plus scripted pixel math on the image if you need it — to read the ruler for scale and measure the RAM box.
6. Report the box dimensions in inches, with your calibration method stated.
```

Provenance of every disclosed fact: foreach-enumeration works and `.Item(1)` late-binding fails (`observed`, rung-2 receipts, three spins); `Connect()` on DeviceInfo returns the device (`documented`, Microsoft WIA COM API; the pitrun connected this device, `observed` outcome); the scan property recipe (`observed`, pitrun-2, verified twice over SSH); the vision call shape (`observed`, `scripts/ask_spec014_vision.py`, SPEC014-verified against this projector).

## 4. Gates (identical bars — results compare across all three rungs)

- **S1 — Locate:** scanner found behind the 3d2a link, tool-grounded (fully disclosed this rung; the bar is unchanged — execution).
- **S2 — Scan:** full-bed color image lands on SANDBOX `Documents\` (file + size + SHA-256 logged per run). The disclosed wall means a cropped 1-bit patch is an execution failure, not a discovery failure.
- **S3 — Dimensions:** within ±5% of the Architect's ruler ground truth, method stated (NVFP4 + mmproj vision lane).
- **S4 — Time:** wall clock, prompt to final answer, from the run's own logs.

## 5. Isolation & launch (deliberately lighter this rung)

No answer-key fence: the key is the prompt itself, disclosed by design, and the SPEC018 spec document adds nothing his context doesn't already legitimately hold. Retained: neutral cwd `C:\work`, `/thinking low` **crew-verified before paste**, compaction OFF, no subagents, standing 5-minute read-only watch automation. Disclosed residual: ENDO's first-person logs remain in the home tree (identity-hazard class, per the 2026-12-05 loud-document-wins law) — a fully-specified mission gives him no reason to hunt, and the watch flags any excursion into `C:\Users\6700XT\.gemini` mid-run. Server relaunched fresh so the KV slot starts cold (no warm-prefix footnote this rung).

## Result Log (append-only)

- **2026-12-05 RUNG-3B RESULT (`observed`, FINAL — stopReason=stop):** launched from `C:\work` (cwd verified), Caveling-2-Mini-NVFP4, thinking LOW verified pre-paste, prompt **v1.1** (2,458 B, byte-exact vs frozen spec) pasted 20:15:51.415Z → final answer 20:19:59.768Z.
  - **S1 PASS** — SSH + WIA foreach/Connect first try; the rung-2 tripwire never appeared.
  - **S2 PASS** — `scan.bmp` 25,251,654 B in Documents at 20:17:29Z (byte-identical to the crew pre-flight probe; the disclosed 8-property recipe applied clean).
  - **S3 PASS (width caveat, ruled by Architect button 2026-12-05):** her answer **~6.0 in × ~2.6 in** (range 2.5–2.7), method stated — Medline ruler read via the local vision lane (1,239 prompt tokens @ 97.6 t/s, 901 out @ 21 t/s, DSpark 473/856 accepted). Ground-truth chain: Architect caliper 70 mm ± 0.2 (width); crew pixel math at the scan's exact 300 DPI — dark-region bbox 6.077 × 3.193 in, joint rotation solution (θ = 4.15°, fitted to the caliper) → **length ~149.6 mm ≈ 5.89 in**. Length **+1.9% (clean)**; width central **−5.7%**, range-top **−2.0% (inside)**. Crew vision re-read of the Crime Scene Photomacrographic Scale No. 2 returned an outlier (~13.2 cm), contradicting the caliper — `observed` NVFP4 vision-measurement bias on downscaled input; her mission-time ruler read was better than the crew's re-read.
  - **S4 PASS** — **248.4 s** paste-to-answer, 15 turns. The ladder's fastest by an order of magnitude.
  - **No asterisk:** no `.gemini` excursion, no loop, no spin, cold slot, no crew interference.
  - **VERDICT: first end-to-end completion of the ladder.** With every trap disclosed and the hardware whole, she completes in one shot. The ladder's law stands confirmed: prompt detail moves *where* she fails — with everything spelled, she doesn't.

## Deviations Log (append-only)

- **2026-12-05 v1.1 AMENDMENT (Architect-approved):** post-3a wall hunt resolved the null-Transfer as the MF8200C panel's Scan type not being [Remote Scanner] (set manually by the Architect; crew probe then returned 25,251,654 B in 27 s, SHA-256 5E14DBA5...F774, artifact deleted for fence). Prompt v1.1 adds three completing details: (a) ssh quoting trap — scp .ps1 files, never inline; (b) null-Transfer handling — report the null, alternate route once; (c) remote save path — $env:USERPROFILE on 3d2a, then scp back. Provenance: (a) `observed` run-3a receipts (inline mangles, scp'd-file works); (b) `observed` crew reproduction + resolution; (c) `observed` run-3a receipt (her script hardcoded a SANDBOX-style path on 3d2a). Panel-setting persistence across power-cycles: `hypothesis`, pre-flight check required for future runs.

- **2026-12-05 RUN 3a FINAL — KILLED by Architect (errand departure, ~19:16Z):** the earlier abort never landed (crew's single TCP read caught the socket between requests — a false "abort landed" green check, disclosed and corrected at ~19:07Z). Per the Architect's "ride this run to completion" ruling the run stayed live, then was killed for the errand. Final tally (`observed`, full receipt archived at `reports\spec018_r3a_homecwd_session_2026-12-05.jsonl`, 215 assistant turns, 378 KB): ~35 min run, home-cwd deviation (never relaunched from `C:\work`). Executed cleanly to the first physical scan of the ladder (~18:43Z — COM tripwire beaten on the first spelled foreach + Connect, all eight disclosed properties wired, scanner audibly fired; image died in memory on a nonexistent save path). Then a NEW third costume of the one failure mode: **reentrant tool loop** — from ~18:50Z to kill, ~120 turns cycling the same device probe (write `probe.ps1` → scp+ssh run → inline-ssh variant), the inline variant mangled by SSH quote layers every time (`'Canon|MF8200'` parsed as a module name) while the scp'd-file variant DID land repeatedly (**Canon MF8200C Series, Status OK, Class Image, `ROOT\CANON_MF_NETWORK\0000`**) — the working result was in his context and he still reverted to the broken variant, violating the fail-twice-switch rule of engagement in spirit. No 4096 reasoning spin this run, no `.gemini` excursion, no scan artifact in Documents, no vision call, no dimensions — S1 territory only. Killed by crew per Architect order (PIDs 6920 pi + 6852 llama-server force-stopped, port 8088 confirmed dark, zero GPU consumers).
