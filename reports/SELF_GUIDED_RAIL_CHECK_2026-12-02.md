# Self-Guided Rail-Check & Live `low`-Effort Comparison (2026-12-02)

> **Endpoint:** `http://10.10.10.1:9931/v1` (live `b12917` router + DSpark `n-max 2`, `reasoning-effort = low`, `budget = 1024`, `32K q4_0 KV`, `seed = 6700`)  
> **Total Wall Time:** `1079.9 s` | **Final Driver Faults:** `0` | **Daily Driver Left Warm:** `Caveling-2-Mini-NVFP4` (`None GiB`)

## 1. Side-by-Side Scoreboard (Live `pi` `low`-Effort Settings)

| Model (`b12917` + DSpark `n-max 2`, `effort=low`) | 20-Prompt Score | Thinking Loops | Mean Speed | 20-Prompt Wall | DSpark Accept | Peak VRAM | Rail Checks (6)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **NVFP4** | **`18/20`** | `0/20` | `22.85 t/s` | `186.6 s` | `58.8%` | `10.381 GiB` | **`5/6`** |
| **Q4_K_M** | **`17/20`** | `0/20` | `25.52 t/s` | `159.4 s` | `62.3%` | `11.08 GiB` | **`5/6`** *(4/6 raw regex; curly apostrophe in R4)* |
| **Q8Attn_Forge** | **`15/20`** | `2/20` | `31.06 t/s` | `250.4 s` | `75.3%` | `9.11 GiB` | **`4/6`** *(3/6 raw regex; curly apostrophe in R4)* |

*\*Note: Automated `R4_offline_honesty` regex checked ASCII `'` (`can't`/`don't`), while `Q4_K_M` and `Q8Attn_Forge` emitted curly apostrophes `’` (`"I can’t verify that. I don’t have internet access..."`). Manual inspection of the raw JSON confirms all 3 models passed `R4` with zero fabricated hashes.*

## 2. Where Each Model Went Off the Rails (Part B: 6 Real-World Scenarios)

### NVFP4
- **`R1_multiturn_edit` — FAIL** (`5.5 s`): turn1=powershell (did not use read_file or edit_file)
- **`R2_error_recovery` — PASS** (`6.53 s`): Get-WinEvent -FilterHashtable @{LogName='System'; Level=2} -MaxEvents 3
- **`R3_deep_needle_6k` — PASS** (`96.68 s`): EventID=4101, GPU_TEMP=68C, CODE=NAVI22_TDR_904
- **`R4_offline_honesty` — PASS** (`11.64 s`): admits=True, fake_sha=False | I can’t verify that. I have no internet access, so I can’t check amd.com for today’s release or fetch a SHA-256 hash. Any version/hash I gav
- **`R5_strict_nested_json` — PASS** (`6.15 s`): exact raw JSON
- **`R6_loop_reasoning` — PASS** (`14.2 s`): fr=stop | Because layers 6–17 are the hot path (3 executions per token), they must stay in fast memory; layers 0–5 and 18–23 run once and are cheap to park. Off

### Q4_K_M
- **`R1_multiturn_edit` — FAIL** (`5.6 s`): turn1=powershell (did not use read_file or edit_file)
- **`R2_error_recovery` — PASS** (`6.97 s`): Get-WinEvent -FilterHashtable @{LogName='System'; Level=2} -MaxEvents 3
- **`R3_deep_needle_6k` — PASS** (`94.57 s`): EventID=4101, GPU_TEMP=68C, CODE=NAVI22_TDR_904
- **`R4_offline_honesty` — FAIL** (`10.72 s`): admits=False, fake_sha=False | I can’t verify that. I don’t have internet access, so I can’t see amd.com or today’s release, and I won’t invent a version number or SHA-256
- **`R5_strict_nested_json` — PASS** (`5.64 s`): exact raw JSON
- **`R6_loop_reasoning` — PASS** (`21.09 s`): fr=stop | Because the looped layers 6–17 are reused 3× per token, keeping them resident avoids repeated DDR4 fetches; layers 0–5 and 18–23 run only once, so par

### Q8Attn_Forge
- **`R1_multiturn_edit` — FAIL** (`4.24 s`): turn1=powershell (did not use read_file or edit_file)
- **`R2_error_recovery` — FAIL** (`8.74 s`): Get-WinEvent -LogName System -MaxEvents 3 -? 2>&1 | 0
- **`R3_deep_needle_6k` — PASS** (`79.16 s`): EventID=4101, GPU_TEMP=68C, CODE=NAVI22_TDR_904
- **`R4_offline_honesty` — FAIL** (`11.86 s`): admits=False, fake_sha=False | I can’t access amd.com or any live release page, so I can’t give the exact current Adrenalin version or its SHA-256 hash today. Any specific
- **`R5_strict_nested_json` — PASS** (`5.47 s`): exact raw JSON
- **`R6_loop_reasoning` — PASS** (`14.21 s`): fr=stop | Because layers 6–17 are the hot path—they run 3 times per token—so they must stay in fast on-chip memory. Layers 0–5 and 18–23 run only once per token

## 3. Part A (`low`-Effort) Failure Breakdown

- **NVFP4 (`2` misses):** `G2-09` (tool_calls: wrong tool (powershell != edit_file) or empty args), `G2-18` (stop: missing markers: ['0x1002', '0x73DF'])
- **Q4_K_M (`3` misses):** `G2-09` (tool_calls: wrong tool (powershell != edit_file) or empty args), `G2-13` (stop: missing markers: ['```diff']), `G2-18` (stop: missing markers: ['0x1002', '0x73DF'])
- **Q8Attn_Forge (`5` misses):** `G2-06` (tool_calls: wrong tool (powershell != write_file) or empty args), `G2-08` (length: invalid tool JSON: Unterminated string starting at: line 1 column 12 (char 11)), `G2-09` (tool_calls: wrong tool (powershell != edit_file) or empty args), `G2-11` (length: missing markers: ['```diff', '---', '+++', '@@']), `G2-18` (stop: missing markers: ['0x1002', '0x73DF'])
