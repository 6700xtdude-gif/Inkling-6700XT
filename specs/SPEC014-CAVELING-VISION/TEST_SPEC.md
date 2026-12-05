# SPEC014 — Caveling-2-Mini Vision Projector (`mmproj Q8_0`) Residency + Utility Test

**spec_id:** SPEC014-CAVELING-VISION · **version:** 1.0 · **created:** 2026-12-04
**status:** FROZEN 2026-12-04 — Tier B checklist filled via a Grok 4.7 vision subagent (cloud eyes, `observed` machine-reported; 6700XT may veto any item at review since he looks at this image daily)
**author:** GLM-5.3 (OpenCode, opencode-go), ordered by 6700XT ("Draft SPEC014 first", 2026-12-04)
**engine:** `C:\llama.cpp\llama-server.exe` (`llama.cpp 1.1.0-dev b12917`, commit `b9073e548`)
- `llama-server.exe` SHA-256: `DDCDAEF987F97C56A6F074C3914E8E2AFABA78F7B933EE5F681AAEABA529BB93` (re-verified on disk 2026-12-04, matches the SPEC013 freeze record)
- `ggml-vulkan.dll` SHA-256 (from SPEC013 freeze, re-verify at preflight): `6C26D1545DF2B54DAA392540821D1BF6582DD00FAAC0A2E6F0C0AA7E64001508`
- `--mmproj` flag present in `llama-server --help` (`observed` 2026-12-04). DISCLOSED: flag existence is not load proof (SPEC010 C2 lesson — the DSpark drafter had its flag present and still failed to load). PRETEST-S14 gates this lane.
**seed:** `6700` everywhere · **temp:** `0.0` · **colab cost:** `0.00 CU` · **GPU cost:** one serial queue, ~35–45 min total

---

## 1. Question & Single-Lever Hypothesis

The sealed SPEC010 V2-5 daily driver (`Caveling-2-Mini-NVFP4` + DSpark `n-max 2`, 32K `q4_0` KV, loop-pinned `-ot`, `-ub 128`) is text-only by design: the forge strips the vision tower, no `mmproj` file has ever been served on this rig (`observed`), and live `pi` gets `"tool image omitted: model does not support images"`. Upstream (`caveman-so/caveling-2-mini-GGUF`, checked 2026-12-04, `documented`) ships a separate projector small enough to plausibly fit:

- `mmproj-Caveling-2-Mini-Q8_0.gguf` — `345,911,360 B` (`0.322 GiB`), SHA-256 `FF510827B8F496F6E0755A374C74D8AEE0AB5186D953E0E3A6D1FB17A98D3F900F` (HF LFS oid)
- `mmproj-Caveling-2-Mini-BF16.gguf` — `641,806,400 B` (`0.598 GiB`), SHA-256 `66B78A259F81B793719C96DEB93D2EA2BF14F14624B42EC1F4ECEFD51DC22C47` (HF LFS oid)

**Single lever:** mounting `--mmproj` on top of the byte-identical V2-5 flag set. Nothing else changes.

- **H1 (residency, `inferred`):** peak dedicated VRAM rises from V2-5's sealed `10.387 GiB` to **~10.71 GiB** (+0.322 GiB projector), staying under the G1 line (`<= 11.5 GiB`, growth `<= 0.15 GiB`).
- **H2 (vision-in, `hypothesis`):** the OpenAI-compatible endpoint accepts a base64 JPEG and returns a sane description — first live mmproj serve on this rig, never measured.
- **H3 (no text regression, `hypothesis`):** with the projector mounted, the sealed 20-prompt battery holds `>= 16/20` with decode inside `23.11 tok/s +/- 10%` (`20.8–25.4 t/s`) and `<= 2/20` thinking loops.

**H0:** any gate red → the projector stays off the daily driver; text-only remains the plan of record, and the README "text-only on purpose" stance gains a measured footnote.

## 2. Frozen Build Record

| File | Size | SHA-256 | Source |
| --- | --- | --- | --- |
| `C:\models\Caveling-2-Mini-NVFP4.gguf` | 18,233,040,256 B (16.98 GiB) | `EE853CE261856BA163A3A7B57712FB6C0302065257ED4359FBE1856979126117` | SPEC010 §2 (re-verify at preflight) |
| `C:\models\dspark-Caveling-2-Mini-Q8_0.gguf` | 404,128,928 B (0.38 GiB) | `A042EF0A944DA93159CA28A31537098A80421E26DFF6DE577598BEC08182EA87` | SPEC010 §2 (re-verify at preflight) |
| `C:\models\mmproj-Caveling-2-Mini-Q8_0.gguf` (to download in DL-S14) | 345,911,360 B (0.32 GiB) | `FF510827B8F496F6E0755A374C74D8AEE0AB5186D953E0E3A6D1FB17A98D3F900F` | HF LFS oid, `documented` 2026-12-04 |
| `colab\data\spec014_vision_card.jpg` (Tier A image, generated 2026-12-04) | 28,618 B | `C6740B304BCE057B310C5530AA2D75BF2E77E658A5C9E465DC561890B8429CDF` | `observed` — drawn by `System.Drawing` (white 800x600 canvas; red square top-left; blue circle top-right; green triangle bottom-left; yellow star bottom-right; bold black text `SPEC014 6700` center) |
| `C:\Users\6700XT\Pictures\desktop_wallpaper_6700xt.jpg` (Tier B image, personal desktop — image itself is NEVER committed; only the model's text reply lands in `reports\`) | 4,338,095 B | `5792CD28973C3C51DDFEF119B5320F38F6BD5D2DD9C28AB3EAC576B5E09F03F3` | `observed` 2026-12-04; the same image live `pi` tried to read on 2026-12-04 |

## 3. Cells (strictly serial, exclusive GPU lane, router stopped for the whole queue)

Shared serving flags (byte-identical to SPEC010/SPEC013 sealed set): `-ngl 99 -c 32768 -np 1 -ub 128 --load-mode none -fa 1 --cache-type-k q4_0 --cache-type-v q4_0 --temp 0.0 --seed 6700 --jinja -ot "blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU"` plus `-md C:\models\dspark-Caveling-2-Mini-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 -ngld 99` and the new lever `--mmproj C:\models\mmproj-Caveling-2-Mini-Q8_0.gguf`.
Launcher: `scripts/serve_spec014.ps1` (call-operator splat so the `-ot` regex passes verbatim; absolute-path logs). Vision probe: `scripts/ask_spec014_vision.py`.

| Cell | Content | Purpose |
| :--- | :--- | :--- |
| **DL-S14** (0 GPU) | Download `mmproj-Caveling-2-Mini-Q8_0.gguf` to `C:\models\` from `https://huggingface.co/caveman-so/caveling-2-mini-GGUF/resolve/main/mmproj-Caveling-2-Mini-Q8_0.gguf`; SHA-256 must match §2 exactly | Hash-before-spend |
| **PRETEST-S14** | Launch full flag set + mmproj; poll `http://127.0.0.1:8080/health` to 200 (timeout 120 s); 16-tok sanity completion; clean stop; VRAM release confirmed | First live mmproj serve on this rig. Load failure = vision-lane ABORT ONLY (V2-5 text daily driver unaffected) |
| **V1-card** | Boot as PRETEST; run `ask_spec014_vision.py colab\data\spec014_vision_card.jpg reports\spec014_v1_card_reply.json`; sample VRAM every 2 s during image encode | G1 + G2 |
| **V2-wallpaper** | Same server, `ask_spec014_vision.py C:\Users\6700XT\Pictures\desktop_wallpaper_6700xt.jpg reports\spec014_v2_wallpaper_reply.json` | G3 |
| **B1-battery** | Same server config, sealed grader verbatim: `uv run python colab/run_spec003_gates.py --base-url http://127.0.0.1:8080 --label SPEC014-B1-battery --max-tokens 2048 --timeout 180` | G4 — does mounting the projector perturb the text path |
| **B2-bf16** *(conditional, ONLY if V1 fails G2 while G1 passes)* | Swap `--mmproj` to the BF16 projector (download + hash-verify first); rerun V1 | Is Q8_0 the projector's own fault or the mount's |
| **POSTFLIGHT** | Stop server cleanly; restore router via `Start-ScheduledTask -TaskName 'llama-router-9931'`; poll `http://10.10.10.1:9931/health` (observed live bind 2026-12-04) | Router back on the wire |

Router teardown for the queue (Tier 1 mechanical, pre-authorized): `Stop-ScheduledTask -TaskName 'llama-router-9931'`; then `Get-Process llama-server -ErrorAction SilentlyContinue | Stop-Process`; confirm dedicated VRAM released before DL/PRETEST.

## 4. Preflight, Watch Conditions & Crash Protocol (SPEC010 §4–5 verbatim)

1. SHA-256 re-verify of every §2 file present on disk (including the fresh mmproj download) before any GPU time; record in the Result log.
2. GPU idle + port 8080 free; router stopped per §3.
3. Event-log baseline (`Get-WinEvent -FilterHashtable @{LogName='System','Application'; Level=1,2; StartTime=(Get-Date).AddHours(-1)}`), count recorded.
4. Between every cell: same sweep over the last 20 minutes. **TRIP:** any `atieclxx`/`amdkmdag`/`amd` provider fault, any 6008 bugcheck, any WHEA display event, or llama-server dying mid-cell with a non-empty `.err.log` → kill servers, HALT THE QUEUE, append `STATUS: ABORTED` + raw event lines, no auto-retry, no DDU. Restore the router before reporting.
5. VRAM sampling: dedicated-VRAM peak per cell via `Get-Counter '\GPU Process Memory(*)\Dedicated Usage'` sampled every 2 s into `reports/spec014_vram_<cell>.csv`; growth = peak minus post-load plateau. Shared-memory growth only alarms at gigabyte scale (the `-ot` DDR4 staging is expected, SPEC010 note).

## 5. Gates (frozen; deltas reported, 6700XT judges)

- **G1 residency:** peak dedicated `<= 11.5 GiB` AND encode growth `<= 0.15 GiB`. Forecast `~10.71 GiB` (`inferred`). WARN line at `10.8 GiB` (Windows/DWM headroom), not a fail.
- **G2 card utility (Tier A, mechanical ground truth):** the reply must name **>= 3 of 5** frozen elements correctly, each element = shape + matching color: red square, blue circle, green triangle, yellow star, and the text `SPEC014 6700` (the text element counts only if quoted). Wrong color/shape pairing scores zero for that element.
- **G3 wallpaper utility (Tier B, real-world image):** the reply must name **>= 3 of 4** details from the checklist below, chosen to survive the encoder's downscale (big obvious things, not fine detail). Ground truth filled 2026-12-04 by a Grok 4.7 vision subagent that read the image directly (`observed`, machine-reported — disclose in the result report that the ground truth is a cloud vision model's read, not a human's).
  1. A large red dual-fan GPU (graphics card) with black fan blades, metal bracket on the left
  2. Bold white text reading `6700 XT` across the fans
  3. Smaller white text reading `RDNA 2` on the lower shroud
  4. A glowing circuit-tree graphic above the card, cyan on the left and magenta/pink on the right
- **G4 no text regression:** B1 battery `>= 16/20` (V2-5 sealed `17/20`, one-task tolerance frozen in advance), mean decode inside `20.8–25.4 tok/s` (23.11 +/-10%), thinking loops `<= 2/20` (V2-5: `0/20`). DSpark token-weighted acceptance recorded from the `.err.log` (V2-5: `60.2%`).
- Comparisons valid only against the same-day-engine sealed records: SPEC010 V2-5 (`17/20 @ 23.11 t/s`, `10.387 GiB`) and the 2026-12-02 rail-check (`18/20` live low-effort). One lever: mmproj mount.

## 6. Hard Limits

- No README/FACTS/DIGEST/memory writes from this run; no pushes; commit spec + raw artifacts only when 6700XT asks.
- One GPU job at a time; clean server stop between cells; absolute paths everywhere.
- The only authorized download is the §2 mmproj file(s). No new forges, no quantize runs, no engine changes.
- Failure is data: aborted cells keep their `STATUS: ABORTED` lines and logs; nothing is deleted.

## Result Log (append-only)

_(entries appended below as cells complete; no hand-typed numbers)_

## Deviations Log (append-only)

- 2026-12-04 (GLM-5.3, draft-stage correction, chain-of-custody): the draft's §2 Tier B row originally listed `assets\sticker_approved_6700xt.jpg` at `4,338,095 B` — that byte count was actually the wallpaper's (sticker is `385,256 B`), copied from a live-session observation of the wrong file. Before freeze, 6700XT redirected Tier B to the desktop wallpaper and the whole row was replaced (hash `5792CD28...`, size re-measured); the incorrect sticker row never left the draft stage.
