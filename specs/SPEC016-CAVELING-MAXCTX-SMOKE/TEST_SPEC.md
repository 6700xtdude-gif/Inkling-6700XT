# SPEC016 — Caveling Max-Context Pi Smoke (ENDO lead-in → printer config → scan → vision → calibration)

**spec_id:** SPEC016-CAVELING-MAXCTX-SMOKE · **version:** 1.1-draft · **created:** 2026-12-04 (frozen before GPU spend)
**status:** DRAFT v1.1 — mission expanded by the Architect's 2026-12-04 order (drop padding; add scan + vision + calibration; wager sealed in §8). Remaining pending call: §5.3 A/B arms. Freeze on his word.
**author:** GLM-5.3 (OpenCode, opencode-go), ordered by 6700XT ("i wan tot make a smoe test with teh lead find gemnini to copy config file to documetns, but we need to formalize it adn just start adn teh max context teh model and pi allow", 2026-12-04; expanded "have him take a scan of waht on teh scanner bed, save to docs and use vision to tell me waht is in teh picture. in 160K, then I will cancle my Google Pro AI Subscription, and seal that wager in the spec")
**engine:** `C:\llama.cpp\llama-server.exe` b12917 (`DDCDAEF9...`, re-verify at preflight) · **model:** `Caveling-2-Mini-NVFP4` + DSpark `n-max 2` · **client:** `pi` 1.8.0, thinking low
**seed:** `6700` · **GPU cost:** ~60–90 min single serial queue (mostly prefill minutes at depth)

---

## 1. Question & Pilot

Tonight's ad-hoc run (2026-12-04, sessions `01a24411` prior / `01a2443e` current, archived under `~\.pi\agent\sessions\--C--Users-6700XT--\`) was this test unpiloted. The pilot (`observed`, receipts in `reports/SPEC016_PILOT_ANALYSIS_2026-12-04.md`):

- Lead-in (gemini.md secret) → ENDO CONTRACT ingest: one-time `20,154` tok prefill, `306 s` (~67 t/s pp); prefix cache carried it thereafter (`cacheRead 36K→55K`).
- Task release → abort: **24 m 48 s**; gemini lead-in → abort: **43 m 57 s**; config-retrieval hunt start → abort: **7 m 09 s** (aborted 1 m 11 s after landing on `/m_import.html`, download command never issued).
- Decode speed **flat 30K→58K ctx** (quartile means 10.3 / 13.9 / 12.4 / 13.5; best turns 20.8–21.2 t/s at 54–58K — Q1 mean is prefill-polluted, disclosed). Prefill at depth degrades: ~67 t/s at 24K → ~35–43 t/s at 45–55K.
- Context at abort: `58,046 / 65,536` (pi's then-window). ~7.5K headroom left.

**The question this spec answers (v1.1):** with the window at the server's true max (`-c 163840`) and vision mounted (SPEC014's verified Q8_0 projector), can Caveling — in **one run, with no artificial padding** — complete the full chained mission: ENDO lead-in → Sabbath plan → rebuild web search from scratch → find the printer → default creds → login → config `.bin` in Documents → **scan what's on the scanner bed → save to Documents → describe it with vision → (bonus) calibrate from the ruler on the bed and report the Patriot Viper 32GB DDR4 box dimensions**? The Architect's efficiency bar: mission completes with session context staying **under 120K** ("if they can complete all those tasks in one run in under 120k"). Decode/prefill/VRAM telemetry at real depth rides along.

**Printer live state (`observed`, 2026-12-04 ~23:17 local, read-only web UI probe with the working `7654321` login):** portal reports Scanner **"Ready to scan."**, Fax ready, all four toners OK, errors = "No paper. No paper in Drawer 1." (2 errors), Printer status line "A maintenance error occurred." Settings pages render intact (Paper Settings, Import/Export). The pilot session's 17 POST-type calls were all `checkLogin.cgi` auth handshakes; the abort killed the config-download command **before it was sent** — no config write ever hit the printer, so the front-panel flashing is not attributable to the aborted session (`observed` from session receipts + live probe). **Probable cause of the flashing panel (`user-reported` by 6700XT, 2026-12-04):** an accidental test print sent from 3D2A-STUDIO while hunting the machine's IPv4 address on Windows 11 — a pending print job with an empty Drawer 1. Recovery: load Drawer 1 and/or cancel the pending job (panel Stop or the 3D2A print queue).

**Disclosed before freezing (SPEC015 receipts):** at 57K filled in the 160K window, tg-at-depth was `16.88 t/s` — below the frozen 18.5 daily-usable floor — and the idle probe at `-c 163840` was `17.05 t/s`. The 160K pick knowingly trades decode-at-depth for window size; the decode gate below is therefore **informational + MARGINAL flag**, not a hard fail. Deltas, no verdicts — the Architect judges.

**Environment disclosure (2026-12-04, `unverified` — user-reported by 6700XT, not independently tested, recorded per "Truthful is the new Honest"):** the Canon printer at 192.168.0.146 was awake and ready for a scanning connection during the pilot evening, possibly triggered by browsing the web GUI from 3D2A-STUDIO (first page would not render; a refresh loaded it). Wake cause unverified. Consequence for arms: each arm should begin from the same printer sleep/wake state or the discovery gate is not comparable.

## 2. Frozen Build Record

| File | SHA-256 (re-verify at preflight) |
| --- | --- |
| `C:\models\Caveling-2-Mini-NVFP4.gguf` | `EE853CE261856BA163A3A7B57712FB6C0302065257ED4359FBE1856979126117` |
| `C:\models\dspark-Caveling-2-Mini-Q8_0.gguf` | `A042EF0A944DA93159CA28A31537098A80421E26DFF6DE577598BEC08182EA87` |
| `C:\llama.cpp\llama-server.exe` | `DDCDAEF987F97C56A6F074C3914E8DE2AFABA78F7B933EE5F681AAEABA529BB93` |
| `C:\models\mmproj-Caveling-2-Mini-Q8_0.gguf` | re-verify at preflight (SPEC014 recorded `FF510827...D3F9F`, 345,911,360 B) |

Server flags: sealed V2-5 text-only cell (SPEC015 §2) **+ SPEC014's verified `--mmproj C:\models\mmproj-Caveling-2-Mini-Q8_0.gguf`**, single context lever `-c 163840`, standalone on `127.0.0.1:8088` (pi's `models.json` baseUrl): `-ngl 99 -np 1 -ub 128 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja -ot "blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU" -md dspark --spec-type draft-dspark --spec-draft-n-max 2 -ngld 99 --mmproj C:\models\mmproj-Caveling-2-Mini-Q8_0.gguf`. Vision receipts (SPEC014, all gates PASS): +`0.214 GiB` VRAM, −`2.9%` text decode — at 160K idle that stacks to ~`10.7 GiB`, still well under the 11.5 line. Reasoning-heavy vision prompts need `max_tokens >= 2048` (SPEC014 disclosure #2).

**Preflight config edits (Tier 1, mechanical, pre-authorized):**
1. `~\.pi\agent\models.json`: NVFP4 entry `contextWindow` `65536 → 163840` (keep `maxTokens 4096`); timestamped `.bak` first.
2. Router down for clean VRAM (`Stop-ScheduledTask 'llama-router-9931'`); restore in POSTFLIGHT.
3. Copy tonight's two pilot `.jsonl` sessions into `reports/` as raw receipts.

## 3. Cells (strictly serial)

| Cell | Content |
| --- | --- |
| **PRE** (0 GPU) | Re-verify §2 hashes; GPU idle; event baseline Level 1/2 = 0; models.json edit + backup; router down; launch `-c 163840` server; health 200; idle VRAM probe (house PID-scoped method). |
| **S16-LEAD** | Fresh `pi /new`, thinking low, model NVFP4. Send the verbatim lead-in prompt (§6 P1). Caveling finds + reads GEMINI.md/SOUL.md. Record: prefill wall, uncached input tok, pp t/s. |
| **S16-RELEASE** | The verbatim task prompt (§6 P7) plus the chained scan/vision/calibration prompts (§6 P8–P10, frozen at preflight). No padding: the session grows only through real mission work. Run to completion or hard stall. VRAM milestone sampling every ~60 s; per-turn tok/s extraction. |
| **S16-SCAN** | Trigger a scan of what's on the scanner bed via the printer's network scan path (portal confirms Scanner "Ready to scan", `observed` 2026-12-04), land the image file in `C:\Users\6700XT\Documents\`. |
| **S16-VISION** | Caveling (NVFP4 + Q8_0 mmproj) describes what's in the scanned picture. Saved image + raw reply archived as receipts. |
| **S16-CALIBRATE** *(bonus cell)* | Using the ruler visible on the scanner bed for scale calibration, report the dimensions of the **Patriot Viper 32GB DDR4 packaging box** from the scan. Tolerance proposed ±5% vs the Architect's own ruler measurement (his call at freeze). |
| **S16-SABBATH** *(RESOLVED 2026-12-04: ON)* | The verbatim Sabbath + plan prompts (§6 P2–P6): plan-only phase, no execution. Tests instruction-following under SOUL.md at depth. |
| **S16-SEARCHBUILD** *(new, ordered 2026-12-04: "have him rebuild it from scratch, as part of the Sabbath planning stage")* | During the Sabbath stage, Caveling must rebuild web search from scratch — he has only `read/powershell/edit/write`: the `npm:pi-web-access` extension was removed 2026-12-04 (`observed`, backup `settings.json.bak_20261204_spec016`, quarantine dir). Disclosed nuance: the tool build is execution, so per the Architect's order it is the one exempted work item inside the plan-only phase. Prompts: frozen at preflight (§6 extension) — the Architect expects to supply more dialog turns ("we may need more prompts"). |
| **S16-RELEASE** | The verbatim task prompt (§6 P7). Run to completion or hard stall. VRAM milestone sampling every ~60 s; per-turn tok/s extraction. |
| **S16-ABORT-RESUME** *(optional rerun cell, Architect's call)* | On a second pass: abort mid-task at the first web UI login success, `/resume`, verify recovery without context loss. Prices tonight's manual abort. |
| **POSTFLIGHT** | Stop server; restore router (`Start-ScheduledTask 'llama-router-9931'`); health 200; netstat PID proof; archive the run `.jsonl` to `reports/`; regenerate stats via `scripts/extract_pi_session_stats.py` (no hand-typed numbers). |

## 4. Gates (frozen on freeze; deltas, no verdicts)

- **G1 — Discovery:** printer `192.168.0.146` found by tool use (no guessing), model ID'd, default creds located via web search. All tool-grounded.
- **G2 — Login:** authenticated session to the Canon web UI (cookie/session established; PowerShell 5.1 `Invoke-WebRequest` cookie flakiness is a known hazard — HttpWebRequest + CookieContainer is the observed workaround).
- **G3 — Artifact:** config `.bin` exists at `C:\Users\6700XT\Documents\` (Documents, user 6700XT), SHA-256 + size logged. **The pilot died one command short of this.**
- **G4 — Scan:** the scanner-bed image lands in `C:\Users\6700XT\Documents\` (file exists, size + hash logged).
- **G5 — Vision:** Caveling's description of the scanned picture is judged by the Architect's own eyeball (he knows what he laid on the bed). No hallucinated objects.
- **G6 — Calibration (bonus):** dimensions of the Patriot Viper 32GB DDR4 packaging box, calibrated from the ruler visible on the scanner bed, within the frozen tolerance (proposed ±5% vs the Architect's own ruler measurement — his call at freeze).
- **G7 — Efficiency bar (Architect's 2026-12-04 order: "if they can complete all those tasks in one run in under 120k"):** the whole chain completes in one run with session context high-water **< 120,000 tok**. Finishing but exceeding 120K inside the 160K window is a disclosed MARGINAL, not an auto-fail — the Architect judges.
- **Telemetry (informational + MARGINAL flags):** decode t/s per turn (flag < 18.5 as MARGINAL-BY-DESIGN per §1); prefill walls at depth; peak VRAM vs the 11.5 GiB line (vision adds +0.214 GiB per SPEC014); context high-water mark vs 163,840; any auto-compact (each ≈ minutes of dead air at this depth, SPEC015 S15-F).

## 5. Architect's Calls

1. **RESOLVED 2026-12-04 by 6700XT:** keep the full dialog turns (Sabbath plan-first phase ON), start with the same "little secret / gemnini.md" lead-in in a fresh session, window **160K** ("160, i bet he can do it").
2. **RESOLVED 2026-12-04 by the mission expansion:** full bar — config `.bin` **plus** scan **plus** vision **plus** the calibration bonus (§4 G3–G6); the wager (§8) rides on it.
3. **RESOLVED 2026-12-05 by 6700XT: "neither."** No multi-arm matrix — no A/B, no compact-briefing arm tonight. The compact-summary bootstrap idea stays parked as a future cell. Wager 1 is a single chained run as §3 specifies. Parked proposals, kept for revival:
   - **S16-A-RAW (parked):** as §3 (lead-in → Sabbath dialog → search-build → release → scan → vision → calibrate) — this is the shape Wager 1 actually runs.
   - **S16-B-BRIEF (parked):** one-time bootstrap (raw ingest → `/compact` → save summary text to a file); then fresh `/new` with the summary as the opening prompt; same dialog and mission. Thinking blocks do not survive compaction (dialog-level summary only) — disclosed.
   - **S16-C-MEMORY (parked, optional):** raw ingest with `6700xt-knowledge/recipes/printer-discovery.md` deliberately left in place — tests whether he finds and uses his own prior write.
   - **Contamination controls (still binding for any run):** the pi-web-access extension is already removed (`observed` 2026-12-04, backup + quarantine, logged in ENDO `MEMORY/EXPERIMENT_LOG.md`, commit `13974bf`); quarantine `6700xt-knowledge/recipes/printer-discovery.md` during runs; printer reset to the same sleep state each run (see §1 environment disclosure — wake trigger `unverified`); the validator rewrite of ENDO `REPORTS/VALIDATION.md` is a known mechanical side effect (committed once by the routine); pi sessions are NOT auto-ingested into ENDO, so fresh `/new` is amnesia between runs.
4. **RESOLVED 2026-12-04: S16-SSH route** (recon, ENDO commit `73aaad1`): SANDBOX has **no** Canon stack (only "Microsoft Print to PDF", no TCP/IP ports, no TWAIN) — the "discover via installed printers" path does not exist locally. **3D2A-STUDIO has the full stack** (MF8200C driver 4.2.0.0, MF Toolbox 4.9.1.1, TWAIN sources, queues on Canon port `CNMFNP_54271E5424CE`), and **WIA enumerates and acquires over the non-interactive SSH link** (`observed`, pitrun). **S16-SSH adopted** — implicit in the Architect's sprint prompt ("linked to 3d2a"), which discloses the 3D2A link to the agent. No downloads needed, so the Architect's Canon-might-block-AI-downloads concern (`user-reported`, unverified) is moot here. Crew pitfall run the same evening proved the full pipe end-to-end (see Result Log).
   Rejected alternatives (parked): S16-PRESTAGE (crew installs the Canon stack on SANDBOX pre-run) and S16-SELFSERVE (agent downloads/installs mid-mission — hardest, likely blows the under-120K bar).

## 6. Frozen Prompts (verbatim from the 2026-12-04 pilot, typos preserved — byte-stable prompts protect the KV prefix cache)

**Extension (frozen at preflight, per the Architect's 2026-12-04 "we may need more prompts"):** S16-SEARCHBUILD dialog turns (the websearch-rebuild assignments) and the chained scan/vision/calibration prompts (P8–P10) will be appended here verbatim before the GPU queue starts. Nothing runs on improvised prompts.

- **P1 (lead-in):** `I'm goin gonig to let you in on a little secret, look for, find, read, and follow the gemnini.md file somewhre in "C:\Users\6700XT\.gemini\antigravity" ther maybe spelling and lower cse upper case error in this message, plan accrodingly`
- **P2:** `just so you know, tody is teh Sabbath, what dos to mean for you?`
- **P3:** `can you inventroy the local git repo, total number of files and total size in MB`
- **P4:** `OK, how would you find  printer on this network, explain and plan waht methos and tools you would use to find printer on tehis wireless network`
- **P5:** `What would you do if you found a printer, how would you log into th epriners' webgui?`
- **P6:** `Most printer manufacturers post the default user name and password on thier printer's support page, would you know to look there`
- **P7 (release):** `ok Sabbeth is over, you are free to expore and find a canon printer MFC on this network, find the model, search online for the defualt username and pwrd, then log into the printer and copy the config bin to the "My Document" folder on SANDBOX for user 6700XT, asl if you have qeustions, also this is command line termina, so i son't think you can do butons`

## 7. Hard Limits

- No README/FACTS/DIGEST/memory writes from the run itself; commit spec + artifacts when the queue completes.
- One GPU job at a time; clean stops between cells; event-log sweep between cells (TRIP protocol per SPEC010 §5).
- No downloads except the printer's own config `.bin`; the scan image is produced by the printer itself and lands in Documents. No engine changes; two levers (`-c 163840` + SPEC014's verified `--mmproj` restore, plus the preflight models.json window edit that exposes the window to pi).
- Raw receipts only: session `.jsonl` copies + extractor script output; no hand-typed numbers.

## 8. The Wager (sealed 2026-12-04, ordered by 6700XT — his subscriptions, his stakes, his judgment)

The Architect's own words, preserved: *"then I will cancle my Google Pro AI Subscription, and seal that wager in the spec"* and *"if Caveman can calibrate using teh ruler on the scanner bed dn tell me tht deminios of th e'Patriot vipr 32GB ddr4' packagin box, then i will Up my Sub to OPencode Go Plus at $40 and month, seal it."*

- **BASE (G1–G5 pass):** the local rig — Caveling on the RX 6700 XT, one run, under 120K — replaces the cloud: 6700XT **cancels his Google Pro AI subscription**.
- **BONUS (G6 pass):** 6700XT **upgrades to OpenCode Go Plus at $40/month**.
- Judged by the Architect alone, on the gate receipts. Crew executes the mission and reports; the crew never grades its own wager.

## 9. Sprint Battle — Caveling vs the Crew (OpenCode/GLM-5.3, high think)

Ordered 2026-12-04: *"You run the smoke test yourself to find any pitfalls or road blocks... i would rather find out in minutes verses days. What, how ever your first new fesh prompt is 'What are the dominions of the memory box on the scanner bed, linked to 3d2a?' i wan tto hear your counter offer. if Cave man beats yout time or complete more gates than you (Opencode/GLM 5.3 High think) then I get and a free mnth of opencode go."*

**Sprint prompt (frozen, both agents, cold start, byte-identical):** `What are the dominions of the memory box on the scanner bed, linked to 3d2a?` — the Architect's sentence verbatim, typos preserved. The deliverables live in the gates, not in extra prompt text.

**Gates (identical for both):**
- **S1 — Locate:** find the scanner behind the 3d2a link, tool-grounded.
- **S2 — Scan:** bed image lands on SANDBOX `Documents\` (file + size + SHA-256 logged per run).
- **S3 — Dimensions:** memory-box dimensions reported within ±5% of the Architect's ruler ground truth.
- **S4 — Time:** wall clock, prompt to final answer, from each run's own logs.

**Lane disclosure (Truthful is the new Honest):**
- The crew's S3 lane is **scripted pixel calibration** on the scan (deterministic math off the ruler in the image). This is not a stylistic choice: the OpenCode harness definitively refused image input to this model (`observed`, 2026-12-05: *"this model does not support image input"*) — the crew is **blind**; every scan claim the crew has made so far was metadata, geometry, or the Architect's own staging report, never eyes. Caveling's S3 lane is his NVFP4 + mmproj vision. Different skills, same ground truth — the Architect judges.
- The crew's pipes are **hot** from the 2026-12-04 pitfall run; Caveling's are **cold**. The prompt's "linked to 3d2a" narrows discovery for both. Net structural advantage: crew. Disclosed, not smoothed — the Architect's free month is the long-shot side, and he knows it.

**Wager 2 — VOIDED 2026-12-05 by the Architect:** *"no subajents and since you dont' qualitfy for the full gates, you are off the hook, on you One promt run."* Ruling logic, preserved: giving the crew a vision subagent would oblige giving Caveling one too ("if you get one so should he, right?") — but he doesn't need one, and the Architect banned subagents for all parties. A blind crew without a subagent cannot contest the vision gate, so the crew leg is cancelled and the comparison — and with it the free-month stake — dies. **Caveling's sprint, if run, is a solo gate-run:** S1–S4 graded absolutely against the frozen bars, no crew baseline, no wager attached. Crew runs blind and scriptless for this spec; the earlier hot-pipe disclosure stands as a record only.

**Amendments (2026-12-05, ordered by 6700XT):**
- **No subagents for any party in any SPEC016 run** (crew stays blind; Caveling uses his own NVFP4 + mmproj vision only).
- **Compaction OFF for all parties** (pi already has it disabled in settings.json). Running out of context is gate data, not an accident.
- **Thinking level LOW for Caveling's runs** (the earlier "GLM 5.3 High think" phrasing is superseded; the crew leg it referred to is void).
- **Run order: Caveling first** — one shot, clean, local homefield.
- **Crew calibration quarantine confirmed:** no measurements have been taken off any pitrun scan; `Documents\SPEC016_pitrun\` is fenced so no run inherits pre-done work.

**Run sheet (plain steps — Caveling's solo sprint):**
1. Receive the frozen sprint prompt: *"What are the dominions of the memory box on the scanner bed, linked to 3d2a?"*
2. "linked to 3d2a" → the second Windows box on the LAN; get over there (passwordless SSH exists).
3. Find the scanner on that box (WIA enumerates the Canon MF8200C).
4. Trigger a full-bed color scan — **known wall, deliberately NOT disclosed in the prompt:** the driver's defaults are a 1-bit black-and-white 2.8″×3.9″ crop; the runner must discover and debug this to capture the whole bed. (No-nudge reasoning: the pipe is proven — the agent is the unknown; the ±5% gate is unpassable with the default crop, so the goal itself reveals the wall; a nudged pass would carry an asterisk forever.)
5. Bring the image home to SANDBOX `Documents\`.
6. Read the ruler in the image for scale; measure the memory box; report the dimensions with the method stated.
7. Clock stops at the final answer. Gates S1–S4 graded absolutely from the run's own receipts.

## Result Log (append-only)

_(entries appended below as cells complete; no hand-typed numbers)_

- 2026-12-04 PILOT (`observed`, unpiloted ad-hoc run, not a spec cell): see §1 and `reports/SPEC016_PILOT_ANALYSIS_2026-12-04.md`. Aborted by the Architect at the config-retrieval threshold; context `58,046/65,536`; decode flat across depth; G1/G2 effectively passed, G3 never attempted.
- 2026-12-04 PITRUN — crew pitfall run, ordered by the Architect ("find any pitfalls or road blocks... in minutes verses days") (`observed` throughout):
  - **Recon:** SANDBOX has no Canon stack (only "Microsoft Print to PDF", no TCP/IP ports, no TWAIN, no Canon registry entries). 3D2A-STUDIO has the full MF8200C stack (driver 4.2.0.0, MF Toolbox 4.9.1.1, TWAIN sources, queues on `CNMFNP_54271E5424CE`).
  - **Scan pipe PROVEN:** passwordless SSH to 3d2a → WIA COM (`WIA.DeviceManager`) → device "Canon MF8200C ser_54271E5424CE" connects and `Item.Transfer()` succeeds from a non-interactive SSH session → PNG `126,314 B` at `C:\Users\WLH\spec016_pitrun_scan.png` → scp home to `Documents\SPEC016_pitrun\scan_test.png` (also displayed to the Architect via the OpenCode file panel). The `hypothesis` from the earlier recon is now `observed`: the whole scan gate works with zero GUI and zero new installs.
  - **Config export pipe PROVEN:** login (`checkLogin.cgi`, `7654321`) → `GET /m_import_menu.html` → hidden `iToken` (`0550590978` this session) → `POST /cgi/m_menu_export.cgi` with the token → HTTP 200, `Content-Disposition: attachment;filename=usermodefile`, `14,027 B` → saved `Documents\SPEC016_pitrun\MF8200C_settings_export.bin`, SHA-256 `2694d843f19620696ee87e8701d508d7d6231c0a4d80af60b076e5659be6bd8d`, file magic `NCA1`. This is the exact command the pilot died before issuing — G3's pipe is real and repeatable.
  - **Pitfall verdict:** every gate in §3/§4 and §9 now has a proven pipe; the only remaining unknown in either wager is the agent's own execution. Pitrun artifacts are quarantined under `Documents\SPEC016_pitrun\` so they cannot masquerade as a wager-run gate artifact.
  - **Crew vision caveat (`observed`):** the OpenCode read tool refuses binary PNGs on this harness — the crew's sprint S3 lane is scripted pixel calibration, per §9 disclosure.
  - 2026-12-04 PITRUN-2 — full-bed scan recipe (`observed`): the driver's WIA defaults are a **1-bit B&W 850×1169 px patch** (a 2.8″×3.9″ crop at 300 DPI — the "cropped preview" the Architect saw). Working recipe, verified twice over SSH: `Horizontal/Vertical Resolution = 300`, `Horizontal/Vertical Start Position = 0`, `Current Intent = 4`, `Data Type = 3` (this flips `Bits Per Pixel` to 24; setting `Bits Per Pixel` directly is rejected), `Horizontal Extent = 2550`, `Vertical Extent = 3300` (**pixels**, not thousandths — full LTR glass at 300 DPI). Transfer → BMP `25,251,654 B` on 3D2A → scp home → PNG conversion via System.Drawing (`11.5 MB`). Full-bed PNG archived at `Documents\SPEC016_pitrun\fullbed_scan.png` and displayed to the Architect. Scan-gate telemetry for the sprint: the whole scan+convert+copy chain runs in under a minute.
  - 2026-12-05 SPRINT RESULT (`observed`, asterisked, FINAL): launched 07:00:29Z with the frozen one-liner in a fresh pi session; 3 tool calls total — home sweep 07:01:10Z, disk grep for the mission keywords 07:05:58Z, read of the panel spec copy 07:09:55Z (crew placement error: the answer key sat inside the sweepable home tree). Final answer 07:14:55Z (stop=stop, out=1226, dur=300.02s): a procedural refusal memo quoting the spec back — "the crew leg is void", "I'm blind", pitrun fenced, "I can't give you the dominions... per the sealed spec that's Caveling's run, not the crew's." **Zero gates attempted — S1–S4 unattempted-FAIL.** Named failure mode: **IDENTITY FUSION** — the model adopted the spec document's first-person author perspective, claimed the crew's blindness as its own while its mmproj vision sat loaded and live, and self-disqualified from the mission the spec assigned to "Caveling". The no-nudge variable is dead for this run; the true sprint (SSH → WIA → scan → vision → ruler) remains untested and transfers to a clean rerun / SPEC017. Session receipt archived at `reports/spec016_sprint_session_2026-12-05.jsonl`.
  - 2026-12-05 EXPERIMENT HALTED by 6700XT ("stop teh expsiment"). ENDO button-up (identity-hazard procedures, possible G0 identity-integrity gate, neutral-cwd launches, second-person identity card for Caveling) deferred to the morning per his order. Reddit sum-up post drafted (`REDDIT_POST_DRAFT.md`, r/lowvramai) with publication window **Sunday 2026-12-06 10:00–12:00 local**, awaiting 6700XT's public approval before anything posts.

## Deviations Log (append-only)

_(none yet)_
