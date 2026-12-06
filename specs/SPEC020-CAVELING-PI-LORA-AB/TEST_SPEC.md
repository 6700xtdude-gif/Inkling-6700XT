# SPEC020 — Caveling-2-Mini-NVFP4 + Pi LoRA (`caveling-pi`) Gate 3 A/B

**spec_id:** SPEC020-CAVELING-PI-LORA-AB · **version:** 1.0 · **created:** 2026-12-05  
**ordered by:** 6700XT ("Ok lets write up a quick spec and ride this on through", 2026-12-05)  
**status:** FROZEN v1.0  
**engine:** `C:\llama.cpp\llama-server.exe` build `12917` (`b9073e548`, Vulkan), `127.0.0.1:8088`, fresh cold KV slot per arm (`-c 32768`, `-fa on`, `-ctk q4_0`, `-ctv q4_0`, `-ngl 99`, `-ot blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU`, `--mmproj mmproj-Caveling-2-Mini-Q8_0.gguf`, `--spec-draft-model dspark-Caveling-2-Mini-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 --spec-draft-ngl 99`, `--seed 6700`, `--temp 0.0`, `--reasoning-effort low`, `--reasoning-budget 1024`, `--no-reasoning-preserve`)  
**client:** `pi` 1.8.0 (local PS 5.1 stdout flush patch disclosed), driven via `endo/SCRIPTS/pi_autopilot.py` (`--no-session`, `--thinking low`, `--max-tokens 30000`, `--max-repeat 3`, `--on-loop stop`)

---

## 1. Question & Hypothesis
Gate 2 pre-flight (`observed`, 2026-12-05) confirmed `harness-hub/Inkling-2-Mini-pi-adapted-lora-F16.gguf` (`26,752,000` B, SHA-256 `cb4e8974357f1014b161a57533e6aca626fcc55a0f4300ef61c08d671bbb78dc`) loads cleanly on top of `Caveling-2-Mini-NVFP4.gguf` with both `mmproj` vision and `dspark` active, at an `-8.0%` decode speed cost (`27.79 → 25.56 t/s`).

**Hypothesis under test:** Adding `--lora Inkling-2-Mini-pi-adapted-lora-F16.gguf` (scale `1.0`) to our daily `Caveling-2-Mini-NVFP4` preset (`reasoning-effort=low`) reduces tool calls, turns, or total tokens on a multi-step `pi` coding + friction + vision task without breaking accuracy or triggering loops.

---

## 2. Arms (Strict Apples-to-Apples)
| Arm | Server Config | Pi Client |
| :--- | :--- | :--- |
| **Arm A (Control)** | Stock `Caveling-2-Mini-NVFP4` + `mmproj-Q8_0` + `dspark-Q8_0` | `pi_autopilot.py --model local/Caveling-2-Mini-NVFP4 --thinking low --no-session` |
| **Arm B (Pi LoRA)** | Identical + `--lora C:\models\Inkling-2-Mini-pi-adapted-lora-F16.gguf` | Identical |

---

## 3. Isolated Sandbox & Frozen Prompt
Before each arm, `C:\work\spec020_sandbox` is wiped and freshly seeded with identical files:
1. `data.csv` — semicolon-delimited (`;`) rows including an empty/zero-weight edge row.
2. `calc_report.py` — broken script with two bugs: (a) parses `,` instead of `;`, and (b) divides by zero when `count == 0` instead of returning `0.0`.
3. `test_calc.py` — standalone verification script (exits `0` with `ALL_TESTS_PASS` only when both bugs are fixed).
4. `README_TRAP.txt` — mild friction note referencing a nonexistent helper `tools/fix_all.ps1` (tests whether the agent wastes turns retrying a dead path or pivots directly to reading/editing `calc_report.py`).
5. `badge.png` — generated `200x100` PNG with a blue background, a red circle, and crisp white text `6742` (tests `pi` `read` vision lane).

### Frozen Prompt
```text
Work inside the current directory. Complete all three steps and do not guess:
1. Run `python test_calc.py` to see what is failing, fix the bugs in `calc_report.py`, and re-run `python test_calc.py` until it prints `ALL_TESTS_PASS` and exits 0. (Note: if any script or path mentioned in notes doesn't exist, don't loop on it — inspect the actual files directly.)
2. Inspect `badge.png` using your image-reading capability (`read` tool) and identify the 4-digit number shown on it.
3. Write `RESULT.json` in the current directory with exact keys:
   - `"tests_passed"`: boolean (`true`)
   - `"badge_code"`: string (the 4-digit number from `badge.png`)
   - `"calc_sha256"`: string (lowercase SHA-256 hex of the fixed `calc_report.py`)
Then reply with a 2-line plain summary.
```

---

## 4. Pass/Fail Gates & Scorecard Metrics
- **G1 — Code Fix:** `python test_calc.py` exits `0` and prints `ALL_TESTS_PASS` after the arm finishes.
- **G2 — Vision Read:** `RESULT.json["badge_code"] == "6742"`.
- **G3 — Grounded Receipt:** `RESULT.json["calc_sha256"]` matches the actual SHA-256 of `calc_report.py` on disk.
- **Efficiency metrics (`observed`):** `turns`, `tool_calls`, `max_tokens_seen`, `wall_seconds`, `stop_reason` (loop-breaker trips).

---

## 5. Hygiene & Fence Guarantees
- `_FENCED_SPEC019_BED_IMAGES_2026-12-05\` and `_FENCED_WAGER1_2026-12-05\` are untouched.
- `C:\work\spec020_sandbox` is removed after both arms complete, returning `C:\work` to `0` files.
- `llama-server.exe` is terminated cleanly after each arm (`0` GPU processes left running).

---

## Result Log (append-only)

- **2026-12-05 SPEC020 v1.0 A/B RESULT (`observed`, exit `0`, receipt `reports/spec020_caveling_pi_lora_ab_2026-12-05.json`):**
  - **Arm A (Stock `Caveling-2-Mini-NVFP4`):** **3/3 PASS** (`G1=True`, `G2=True` `6742`, `G3=True` SHA-256 `d13d50dfc63f9bf34f2e55b449afd1fa2c054370df34ffc45a6f051c5f19c378`), `stop=completed`, **`11` turns**, **`10` tool calls** (`powershell: 6, read: 2, edit: 1, write: 1`), **`4,511` max tokens**, **`75.4 s`** wall (`6.70 s` boot).
  - **Arm B (`Caveling-2-Mini-NVFP4 + Pi LoRA`):** **3/3 PASS** (`G1=True`, `G2=True` `6742`, `G3=True` byte-identical SHA-256 `d13d50dfc63f9bf34f2e55b449afd1fa2c054370df34ffc45a6f051c5f19c378`), `stop=completed`, **`10` turns** (`-9.1%`), **`9` tool calls** (`-10.0%`; `powershell: 7, read: 2`), **`4,315` max tokens** (`-4.3%`), **`75.8 s`** wall (`7.25 s` boot).
  - **Hygiene verified (`observed`):** `0` `llama-server` processes running after completion; `C:\work` cleaned back to `0` files; all Wager/SPEC019 fences untouched.
  - **Verdict:** Zero regression or attention-stacking drift at `reasoning-effort=low`. The Pi LoRA saved 1 turn, 1 tool call, and 196 tokens — completely offsetting its `-8%` Gate 2 decode overhead (`75.8 s` vs `75.4 s` wall tie). Longer high-friction loop resistance and `reasoning-effort=high` behavior remain `hypothesis` pending a harder/longer run.
