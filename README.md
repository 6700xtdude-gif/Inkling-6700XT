![Inkling 2 Mini on AMD Radeon RX 6700 XT](assets/inkling_6700xt_banner.png)

# Running Inkling 2 Mini on an AMD RX 6700 XT (12 GB VRAM)

<img align="right" width="185" src="assets/sticker_approved_6700xt.jpg" alt="APPROVED BY 6700 XT" />

> **3-Gate Validated Daily Driver (Dec 2, 2026 — `llama.cpp b12917` + DSpark + Live `pi` Verified):**
> - **Validated Daily Driver (`0 CU`, `V2-5` — ALL 3 GATES GREEN):** [**Caveling-2-Mini**](https://huggingface.co/caveman-so/caveling-2-mini) (`Caveling-2-Mini-NVFP4` + `dspark n-max 2`, `b12917`, 32K `q4_0` KV, loop-pinned `-ot`, `-ub 128`, `reasoning-effort = low`).
>   - **Gate 1 (20-Prompt Battery):** **`17/20 @ 23.11 tok/s`** in **`10.39 GiB` VRAM** (`291.1 s` wall, `60.2%` accept, **`0/20` thinking loops**) — **+3 tasks passed, +35% faster decode, and >3× faster end-to-end** than the old `b12615` anchor ([Morning Brief](reports/SPEC010_V2_MORNING_BRIEF_2026-12-02.md), [V2-5 JSON](reports/spec003_gates_SPEC010-V2-5-caveling-dspark2.json)).
>   - **Gate 2 (Live Router Pre-Flight + Live `low`-Effort Battery):** `llama.exe serve --models-preset` honors every `spec-draft-*` INI key live (`has_markov_context=true`, `63.0%` smoke accept, **`10.38 GiB` peak VRAM**, `reasoning-effort = low` forwarded, `0` driver faults). Running the 20-prompt battery at real `pi` `low`-effort settings pushed **`NVFP4` to `18/20` (`186.6 s`, `-36%` wall, `0/20` loops)** and **`Q4_K_M` to `17/20` (`159.4 s`, `-45%` wall)** ([Rail-Check Report](reports/SELF_GUIDED_RAIL_CHECK_2026-12-02.md)).
>   - **Gate 3 (Human `pi --thinking low` Test):** **PASSED** live against the warm router — 6700XT's verdict: *"by far the best local model I have tried to date."*
> - **Zero-Forge Middleweight (`0 CU`, `S12-2`):** Stock `Caveling-2-Mini-Q4_K_M.gguf` + DSpark `n-max 2` hits **`16/20 @ 25.08 tok/s`** (`292.2 s` wall, `11.08 GiB` VRAM, `58.9%` accept, **`0/20` thinking loops**) ([SPEC012 Report](reports/SPEC012_CAVELING_Q4KM_RESULT_2026-12-02.md), [S12-2 JSON](reports/spec003_gates_SPEC012-S12-2-q4km-dspark2.json)).
> - **Speed Pick (`11.22 CU`, `S11-3`):** Forged `11.11 GiB` `Q4G32/Q2G32` (`Q8_0` attn) + DSpark hits **`31.01 tok/s`** (`289.4 s` wall, **`9.11 GiB` VRAM**, `70.7%` accept) at **`15/20`** ([SPEC011 Report](reports/SPEC011_CAVELING_FORGE_RESULT_2026-12-02.md), [S11-3 JSON](reports/spec003_gates_SPEC011-S11-3-q8attn-dspark2.json)).

**A plain-English field guide—with full lab receipts—for running Thinking Machines Lab's 26.5B looped MoE family (**Inkling 2 Mini** and Caveman's concise-reasoning post-train, **Caveling 2 Mini**) on a 2021 mid-range gaming GPU using standard `llama.cpp` on Windows 11.**

If you own a **12 GB AMD Radeon RX 6700 XT** (`gfx1031` / RDNA 2) and just realized it might actually run serious local AI—not just tiny toy chatbots—this repo is built for you. And if you review local AI hardware on YouTube or test builds yourself, every single number on this page has reproducible commands, locked random seeds, and raw JSON logs in [`reports/`](reports/) and [`specs/`](specs/).

**No custom GPU engine is used here.** Every test in this repository runs on official mainline **`llama.cpp`** (`b12917`, Windows Vulkan; earlier `SPEC003–009` baselines were sealed on `b12615`). *(Our custom `6700XT.cpp` engine lives in a separate project for Qwen 3.8 / Qwen 4.)*

### At a Glance

- **The GPU:** 2021 AMD Radeon RX 6700 XT (`12 GB` GDDR6, `12,272 MiB` Vulkan, RDNA 2 / `gfx1031`, ReBAR on)
- **The Rest of the Rig:** AMD Ryzen 5 5600 (6C/12T), `64 GB` DDR4-3200, Windows 11 Pro
- **The Engine:** Official mainline [`llama.cpp` `b12917`](https://github.com/ggml-org/llama.cpp) (`win-vulkan-x64`, includes Inkling-2/Caveling DSpark support `#32218` + Vulkan FA compact bias `#32898`) — no ROCm Linux dual-boot required
- **The Agent Tested:** [`pi`](configs/pi.models.example.json) running real Windows PowerShell and file-editing tasks at a full **32K context window** (~24,000 words of working memory)
- **Measured Speed (`b12917` + DSpark):** **`23.1–31.0 tokens/sec`** (roughly **17–23 words per second**—well ahead of reading speed; earlier `b12615` nodraft baselines ran `14–19.4 tok/s`)
- **Modality Scope:** **Text-only.** Inkling / Caveling 2 Mini has a separate vision projector (`mmproj`) for images; we omit it on purpose so every megabyte of your 12 GB card goes to intelligence, tool calling, DSpark drafting, and 32K memory.

---

## 1. Why This Model Fits a 12 GB Card (The 48-in-24 Trick)

Most ~26B models choke on a 12 GB graphics card because storing and reading 26 billion parameters takes way more than 12 GB of fast memory. Thinking Machines Lab built **Inkling 2 Mini** differently (`26.07B` text parameters, `~26.5B` with its vision tower; ~52–55 GB in full 16-bit precision, released upstream as a `19.53 GB` mixed `NVFP4`/`BF16` checkpoint):

1. **Sparse Mixture of Experts (MoE):** Out of `128` mini-brains ("experts") in every layer, the model only wakes up **`8`** per word. That keeps generation fast even on mid-range memory bandwidth.
2. **48 Layers of Thinking in 24 Physical Layers:** Instead of stacking 48 separate layers in VRAM, Inkling stores **24 physical layers**:
   - **First 6 layers** (`blk.0`–`5`) run once.
   - **Middle 12 layers** (`blk.6`–`17`) loop **3 times per token**, with passes 2 and 3 reading the previous pass's work through a learned cross-pass gate (`108.4 MiB` of `F32` controller weights).
   - **Last 6 layers** (`blk.18`–`23`) run once.

That gives you **`6 + 3×12 + 6 = 48` logical layers** of depth while storing only **24 layers** of weights. Because those middle 12 layers do **triple duty** on every single word, keeping them on the GPU is worth 3× as much as keeping the outer layers on the GPU—which is the whole key to making a 12 GB card punch way above its weight.

*(Deep dive into the C++ loop graph: [`reports/INKLING_LOOP_ANATOMY_2026-11-30.md`](reports/INKLING_LOOP_ANATOMY_2026-11-30.md).)*

---

## 2. Plain-English Glossary (No Jargon Required)

New to running local LLMs? Here are the only five terms you need to understand this entire repo:

| Term | Plain-English Meaning |
| :--- | :--- |
| **VRAM vs. System RAM** | **VRAM** is the fast `12 GB` workbench sitting right on your 6700 XT (`~384 GB/s`). **System RAM** (`64 GB` DDR4) is the much bigger, slower warehouse down the hallway. Things on the workbench fly; trips to the warehouse cost speed. |
| **Quantization (`Q4`, `Q2`)** | Smart compression for AI weights—like saving a giant RAW photo as a sharp JPEG. `Q4` stores each weight in ~4 bits instead of 16; `Q2` squeezes it down to ~2 bits. Smaller files fit better, but compressing too hard makes the model sloppy. |
| **Context Window & KV Cache ("Keys and Values")** | Your conversation's short-term scratchpad. **Keys** are the index tabs; **Values** are the notes. A `32K` context window holds ~24,000 words of chat and tool output. Compressing that scratchpad (`q4_0` KV) is what stops a long conversation from overflowing 12 GB VRAM. |
| **Layer Offloading (`-ot`)** | Deliberately parking the least-used layers in System RAM while locking the hot layers on the GPU. Unlike accidental Windows memory spill (which stalls performance), intentional `-ot` placement stays predictable and smooth. |
| **Tokens/sec (`tok/s`)** | Speed readout. One word is roughly `1.3` tokens, so `14–19 tok/s` equals **~10–14 words per second**—plenty fast to read live as it types. |

---

## 3. Why `Q4` and `Q2` Beat Odd Compression (`Q3`) on the 6700 XT

When people try to cram a big model onto a 12 GB card, they often grab a 3-bit (`Q3`) quant. On the RX 6700 XT with Inkling 2 Mini, **4-bit (`Q4`) and 2-bit (`Q2`) consistently beat 3-bit (`Q3`)** for three concrete reasons:

1. **Clean power-of-two math on RDNA 2 (`gfx1031`):** `4-bit` and `2-bit` pack evenly into standard 8-bit bytes and the 6700 XT's 32-lane **Wave32** compute units (and CPU AVX2 registers), needing only simple bit shifts and masks. Odd `3-bit` weights have to be split across separate 2-bit and 1-bit planes and stitched back together every time a neuron fires.
2. **Inkling's own layer shape:** Inkling's expert down-projection matrices are `1,152` numbers wide—divisible cleanly by `32` (`36 × 32`), but **not** by `256`. Because standard `Q3_K` / `Q4_K` super-blocks expect multiples of 256, those layers silently fall back to 32-weight blocks (`Q4_0` / `Q2_0`) anyway.
3. **Measured proof on this card:** When we raced our `Q4/Q2` custom build head-to-head against a `Q4/Q3` build on the exact same 20 prompts, `Q4/Q2` **tied `Q4/Q3` prompt-for-prompt (`16/20`)**, saved **`2.20 GiB`** of memory, and ran **`+5.2%` faster** (`18.51` vs `17.59 tok/s`).

---

## 4. Three Ways to Run It on `b12917` + DSpark (Pick Your Setup)

You have three tested ways to run the **Caveling / Inkling 2 Mini** family on an RX 6700 XT at full **32K context** on mainline **`llama.cpp b12917`** with Caveman's `0.40 GB` **DSpark** draft head (`--spec-type draft-dspark --spec-draft-n-max 2`), depending on whether you want top accuracy, balanced speed, or peak tokens/sec:

| Option | File Size | Where It Lives (`-ot` outer DDR4, `-ub 128`) | Live 32K Speed | 20-Task Score | Thinking Loops | Best For |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Quality Champion (`Caveling NVFP4` + DSpark)** | `16.98 GiB` *(0 CU)* | Core `NVFP4` (`6.41 GiB`) + 168 `BF16` attn + DSpark in VRAM (**`10.39 GiB`** peak); outer `NVFP4/Q8_0` in DDR4 | **`23.11 tok/s`** *(`291.1 s` wall)* | **`17/20`** | **`0/20`** | **Daily agent / coding / Windows admin work.** Highest accuracy, cleanest headroom (`~1.1 GiB` free), zero Colab setup. |
| **2. Zero-Forge Middleweight (`Caveling Q4_K_M` + DSpark)** | `17.14 GiB` *(0 CU)* | Core `Q4_K/Q5_0` (`7.36 GiB`) + `BF16` attn + DSpark in VRAM (`11.08 GiB` peak); outer `Q4_K/Q5_0` in DDR4 | **`25.08 tok/s`** *(`292.2 s` wall)* | **`16/20`** | **`0/20`** | **Fast zero-CU download** if your desktop VRAM is clear (`~0.43 GiB` margin under `11.5 GiB`). |
| **3. Speed Pick (`Forged Caveling Q8Attn` + DSpark)** | **`11.11 GiB`** *(`11.22 CU`)* | Core `Q4_0` (`6.41 GiB`) + `Q8_0` attn + DSpark in VRAM (**`9.11 GiB`** peak); outer `Q2_G32` (`3.20 GiB`) in DDR4 | **`31.01 tok/s`** *(`289.4 s` wall)* | **`15/20`** | `2/20` | **Maximum decode speed & lightest VRAM (`9.11 GiB`)** when speed beats the last 2 gates. |

*Earlier `b12615` Inkling-2-Mini setups (`UD-Q4_K_XL` `16.42 GiB` @ `13.9–14.4 tok/s`, `Q4G32/Q2G32` `11.11 GiB` @ `17.2 tok/s` `14/20`, and 100%-VRAM `CleanS2` `10.59 GiB` @ `19.4 tok/s` `13/20`) remain archived in Section 8 below as historical baselines.*

### How We Built Option #3 (Google Colab QAD Forge)

To test whether native RDNA 2 `Q4_0`/`Q2_0` blocks could beat `NVFP4` speed while keeping Caveling's `17/20` score, we built a **one-click Google Colab notebook** ([`colab/SPEC011_Caveling2_Colab_QAD.ipynb`](colab/SPEC011_Caveling2_Colab_QAD.ipynb), forked from [`colab/SPEC009_Inkling2_Colab_QAD.ipynb`](colab/SPEC009_Inkling2_Colab_QAD.ipynb)) that runs on a T4 or L4:

- It pulls the official `19.53 GB` checkpoint directly inside Colab, strips the unused vision tower, keeps the **3× looped middle experts at 4-bit (`Q4_0`, `~6.41 GiB`)**, and compresses the **1× outer experts to ~2.25-bit (`Q2_G32`, `~3.20 GiB`)** with 40-step activation-calibrated healing (`seed = 6700`, `0/24` reverts, `-54.5%` outer MSE loss).
- On `b12917` + DSpark, that delivered **`31.01 tok/s`** (`70.7%` draft accept, `9.11 GiB` VRAM) at **`15/20`**—proving that `Q4_0` core blocks are RDNA 2's speed king while outer-expert precision in DDR4 carries the last 2 quality points.

---

## 5. Four Windows 11 Tricks That Make It Sing

Even with the right file, Windows + Vulkan will trip you up if you launch with default settings. These four fixes made the difference between a sluggish stall and a daily driver:

1. **Pin the 3× Middle Layers in VRAM, Park Only the 1× Outer Layers in RAM:**
   Using `llama.cpp`'s simple `--n-cpu-moe 12` flag blindly dumps layers `0..11` to System RAM—meaning half of your 3× looped middle core ends up over the slow PCIe bus. Instead, use a loop-aware `-ot` filter so **all attention, dense wiring, and layers `6..17` stay in GDDR6**:
   ```text
   -ngl 99 -ot "blk\.([0-5]|1[8-9]|2[0-3])\.ffn_.*_exps\.=CPU"
   ```
   *(If you run the `10.59 GiB` **Speed Pick** fully inside VRAM, drop `-ot` completely and pass `-ub 128`.)*

2. **Fix the Windows `mmap` Prompt Stall (`--load-mode none`):**
   With default memory-mapping (`mmap`) and `-np 4`, Windows Vulkan stalled prompt reading down to `17.5 tok/s`. Adding **`--load-mode none --parallel 1 --ubatch-size 512`** eliminated paging stalls and jumped prompt processing nearly **3×** (reaching `152–160 tok/s` on 2,000-token agent prompts, `226–251 tok/s` in `llama-bench`).
   *Note on Task Manager:* When `-ot` is active, Windows Task Manager reports the intentionally parked DDR4 experts under **"Shared GPU Memory"** (`~5.8–9.3 GB`). That is normal host-side Vulkan staging—not VRAM overflow—as long as **Dedicated GPU Memory** stays under `~11.5 GiB` (we keep a clean safety margin under `12,272 MiB` so Windows desktop rendering stays smooth).

3. **Dodge the Hugging Face Download Trap (`Mainline_Support`):**
   On `unsloth/Inkling-2-Mini-GGUF`, the root `.gguf` files are built for Unsloth's custom fork. For official `llama.cpp` (`b12600+`), grab the files inside **`Mainline_Support/*.gguf_file`** and save them locally as `.gguf` (our [`scripts/download_inkling.py`](scripts/download_inkling.py) handles this automatically).

4. **Don't Restart Mid-Session (Prefix Cache Saves Minutes):**
   Filling a `20K`-token conversation from scratch takes **`3m 25s`** (`95.8 tok/s`). Once warm, appending your next turn takes **`0.78 seconds`**. Because Inkling's loop architecture disables saving KV state to disk, keep `llama-server` running during a session, don't edit your system prompt mid-chat, and match your client's `contextWindow` (`32768`) 1:1 with `-c 32768`.

---

## 6. How We Test & What Failed (Zero-Hype Receipts)

**Our test discipline:** Before touching the GPU, we write down the exact test, lock the random seed to `6700`, set temperature to `0`, and commit the pass/fail rules to git—so we can't move the goalposts or cherry-pick a lucky run after the fact. Every run is graded on three practical checks:
1. **Does it fit cleanly at 32K?** Dedicated VRAM stays under `11.5 GiB` with zero memory-spill growth.
2. **Can it actually do real work?** A 20-prompt held-out coding, PowerShell, reasoning, and strict JSON tool-call battery ([`colab/data/heldout_pi_smoke_20_seed6700.jsonl`](colab/data/heldout_pi_smoke_20_seed6700.jsonl)).
3. **Is it fast enough to tolerate?** Sustained generation speed (`tok/s`).

### What We Tried That Failed (0-for-8 on Aggressive Shrinking)

We ran eight locked experiments trying to shrink the `11.11 GiB` build further without losing smarts. **Every single cut lost quality:**

- **Starving the experts failed hard:** Dropping the looped core's down-projections to 2-bit crashed the 20-prompt score to **`6/20`** (`30%`). Pushing outer experts down to 1-bit broke tool calling completely (`0/20` plus deterministic grammar-stack crashes).
- **The forum-famous "free 114 MB output-head cut" wasn't free here:** Cutting just `output.weight` from `Q6_K` to `Q4_K` dropped the score by **3 points** when stacked onto an existing GGUF (`11/20`), and still cost **2 points** even when forged clean in one step from original weights (`12/20`).
- **Double-quantizing caused the JSON bug—but fitting 100% in VRAM still trades 1 point:** Trimming embeddings, output head, and attention to `Q4_K` shrunk the file to `10.59 GiB`, let it run **100% inside 12 GB VRAM** at **`19.37 tok/s` (`+12.5%`)**, and initially scored **`13/20`**—breaking our structured JSON test every time. Re-forging that exact map cleanly in one pass on a Colab L4 resurrected the JSON test, yet two other tool-call prompts slipped instead—landing on the exact same **`13/20`** at **`19.36 tok/s`** ([full report](reports/SPEC009_CLEAN_FORGE_RESULT_2026-12-01.md)).

**Where things stand today:** **`Caveling-2-Mini-NVFP4` + DSpark `n-max 2` (`V2-5`, `b12917`, 32K `q4_0` KV, loop-pinned `-ot`, `-ub 128`, `reasoning-effort = low`)** is our **3-Gate Validated Daily Driver** (`17/20 @ 23.11 tok/s`, `10.38–10.39 GiB`, `0/20` loops, live router INI + `pi --thinking low` PASS). **`Caveling-2-Mini-Q4_K_M` + DSpark (`16/20 @ 25.08 tok/s`, `11.08 GiB`)** is the zero-CU middleweight, and **Forged `Caveling Q8Attn` + DSpark (`15/20 @ 31.01 tok/s`, `9.11 GiB`)** is the speed leader. Staged next (`0 CU`): [`SPEC013`](specs/SPEC013-CAVELING-SPLICE/TEST_SPEC.md) local `Q4_0`-core + `NVFP4`/`Q4_K_M`-outer splices.

---

## 7. Quickstart on Windows 11 (Copy-Paste)

### Option A — Recommended Path (`Caveling-2-Mini-NVFP4` + DSpark on `b12917`)

1. **Install or upgrade `C:\llama.cpp` to mainline `b12917`** (required for Inkling-2/Caveling DSpark support; safely backs up any existing folder):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/upgrade_llama_cpp.ps1
   ```
2. **Download `Caveling-2-Mini-NVFP4.gguf` (`18.23 GB`) and `dspark-Caveling-2-Mini-Q8_0.gguf` (`0.40 GB`)** from [`caveman-so/caveling-2-mini-GGUF`](https://huggingface.co/caveman-so/caveling-2-mini-GGUF) into `C:\models\`. *(Or run `python scripts/download_inkling.py` if you want the older `UD-Q4_K_XL` Inkling baseline.)*
3. **Verify the exact VRAM vs. DDR4 layer split before launching:**
   ```powershell
   python scripts/inspect_inkling_tensors.py --path C:\models\Caveling-2-Mini-NVFP4.gguf
   ```
4. **Launch the standalone server (`127.0.0.1:8088`, `32K` `q4_0` KV + loop-pinned `-ot` + DSpark `n-max 2`):**
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/launch_inkling.ps1
   ```
   *(Or launch router mode on port `9931` for `pi`: `C:\llama.cpp\llama.exe serve --models-dir C:\models --models-preset configs\llama_router_presets.ini --models-max 1 --host 127.0.0.1 --port 9931`.)*
5. **Point `pi` (`~/.pi/agent/models.json`) at [`configs/pi.models.example.json`](configs/pi.models.example.json)** so `contextWindow: 32768` matches the server 1:1, then run `pi --thinking low`.

### Option B — Forge the `11.11 GiB` Speed Pick (`31.01 tok/s`) in Google Colab

1. Upload [`colab/SPEC011_Caveling2_Colab_QAD.ipynb`](colab/SPEC011_Caveling2_Colab_QAD.ipynb) and [`colab/data/calibration_corpus_seed6700.jsonl`](colab/data/calibration_corpus_seed6700.jsonl) to your Google Drive (`Gemini_Research_Bridge/`).
2. Open the notebook in Colab, pick a **T4** or **L4** GPU runtime, and click **Runtime → Run all** (check [`colab/README.md`](colab/README.md) for the step-by-step walkthrough).
3. Download the finished GGUF to `C:\models\` and serve it with [`scripts/serve_spec010.ps1`](scripts/serve_spec010.ps1) or [`scripts/launch_inkling.ps1`](scripts/launch_inkling.ps1).

---

## 8. Benchmark Receipts (For Reviewers & Deep Divers)

### Clean-GPU `llama-bench` (`q4_0`/`q4_0` KV, `-fa 1`, `-p 512 -n 128`, 3 reps, `-ot` outer offload)

| Model Quant | `-ub 256` Prompt | `-ub 256` Gen | `-ub 512` Prompt | `-ub 512` Gen | Raw Log |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`UD-Q4_K_XL`** (`16.42 GiB`) | `169.3–172.1 t/s` | `15.42–15.48 t/s` | `230.8–234.1 t/s` | **`15.50–15.76 t/s`** | [`llama_bench_20261121_213537.txt`](reports/llama_bench_20261121_213537.txt) |
| **`UD-Q3_K_XL`** (`12.70 GiB`) | `193.2 t/s` | `16.20 t/s` | `250.8 t/s` | **`16.16 t/s`** | [`llama_bench_20261121_213716.txt`](reports/llama_bench_20261121_213716.txt) |

### How Generation Holds Up Across 32K Context (`-ub 512`, `q4_0`/`q4_0` KV)

| Depth | `UD-Q4_K_XL` `pp512` | `UD-Q4_K_XL` `tg128` | `UD-Q3_K_XL` `pp512` | `UD-Q3_K_XL` `tg128` |
| :--- | :--- | :--- | :--- | :--- |
| `0` | `221.35 t/s` | `14.69 t/s` | `250.68 t/s` | `16.31 t/s` |
| `8,192` | `99.40 t/s` | `14.60 t/s` | `101.68 t/s` | `15.15 t/s` |
| `16,384` | `72.66 t/s` | `14.23 t/s` | `74.19 t/s` | `14.87 t/s` |
| `32,768` | `41.96 t/s` | **`14.09 t/s`** (`-4.1%`) | `43.63 t/s` | **`14.21 t/s`** (`-12.9%`) |

*Generation speed on `Q4` barely flinches across the full 32K window (`-4.1%`) because per-token cost is dominated by the 12 looped layers, not context depth. Reports: [`Q4`](reports/llama_bench_20261121_215044.txt) · [`Q3`](reports/llama_bench_20261121_220739.txt).*

### Live 32K Multi-Turn `pi` Diagnostic Suite (`--thinking low`, `q4_0`/`q4_0` KV)

Three back-to-back Windows PowerShell tasks in one continuous session ([`SMOKE_TEST_SUITE.md`](SMOKE_TEST_SUITE.md), raw telemetry [`reports/smoke_test_32k_q4kv.json`](reports/smoke_test_32k_q4kv.json)):

| Quant | Dedicated VRAM | Task 1 (Hostname) | Task 2 (Event Errors) | Task 3 (Drivers/HW) | Peak Context | Gen Speed | Result |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`UD-Q3_K_XL`** | `9,586–9,593 MB` | `27.60s` *(cold)* | `65.82s` | `92.61s` | `10,156 / 32K` | `14.92–15.17 t/s` | **3/3 PASS** |
| **`UD-Q4_K_XL`** | `10,187–10,199 MB` | `27.49s` *(swap)* | `143.63s` | `124.86s` | `7,964 / 32K` | `13.90–14.40 t/s` | **3/3 PASS** |

### Caveling-2-Mini + DSpark Finalists (`llama.cpp b12917`, 20-Prompt Seed-6700 Battery, 32K `q4_0` KV)

| Role | Build (`-ot` outer DDR4, `-ub 128`, DSpark `n-max 2`) | Peak VRAM | Decode Speed | Battery Wall | 20-Task Score | Loops (`fr=length`) | Report |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Quality Champion (`V2-5`)** | **Caveling `NVFP4`** (`0 CU`) | **`10.39 GiB`** | `23.11 t/s` | `291.1 s` | **`17/20`** | **`0/20`** | [`SPEC010_V2_MORNING_BRIEF_2026-12-02.md`](reports/SPEC010_V2_MORNING_BRIEF_2026-12-02.md) |
| **Zero-Forge Middleweight (`S12-2`)** | **Caveling `Q4_K_M`** (`0 CU`) | `11.08 GiB` | `25.08 t/s` | `292.2 s` | **`16/20`** | **`0/20`** | [`SPEC012_CAVELING_Q4KM_RESULT_2026-12-02.md`](reports/SPEC012_CAVELING_Q4KM_RESULT_2026-12-02.md) |
| **Speed Pick (`S11-3`)** | **Forged Caveling `Q8Attn` (`Q4G32/Q2G32`)** (`11.22 CU`) | **`9.11 GiB`** | **`31.01 t/s`** | **`289.4 s`** | **`15/20`** | `2/20` | [`SPEC011_CAVELING_FORGE_RESULT_2026-12-02.md`](reports/SPEC011_CAVELING_FORGE_RESULT_2026-12-02.md) |
| *Old Inkling on `b12917` (`V2-2`)* | *Old Inkling `11.11 GiB` (`Q4G32/Q2G32`)* | `9.11 GiB` | `32.23 t/s` | `264.4 s` | `13/20` | `4/20` | [`SPEC010_V2_MORNING_BRIEF_2026-12-02.md`](reports/SPEC010_V2_MORNING_BRIEF_2026-12-02.md) |

### Earlier Inkling-2-Mini Hybrid Finalists (`llama.cpp b12615`, 20-Prompt Seed-6700 Battery, 32K `q4_0` KV)

| Build | Placement | Peak Dedicated VRAM | Decode Speed | 20-Task Score | Report |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Shipped Hybrid (`11.11 GiB`)** | `-ot` outer DDR4, `-ub 512` | `11.271 GiB` | `17.12–17.22 t/s` | **`14/20`** | [`SPEC009_CLEAN_FORGE_RESULT_2026-12-01.md`](reports/SPEC009_CLEAN_FORGE_RESULT_2026-12-01.md) |
| **CleanS2 (`10.59 GiB`)** | **100% VRAM** (no `-ot`, `-ub 128`) | `11.482 GiB` | **`19.36–19.37 t/s`** | **`13/20`** | [`SPEC009_CLEAN_FORGE_RESULT_2026-12-01.md`](reports/SPEC009_CLEAN_FORGE_RESULT_2026-12-01.md) |

---

## 9. Repository Map

| Path | What It Does |
| :--- | :--- |
| [`configs/llama_router_presets.ini`](configs/llama_router_presets.ini) | Ready-to-run `llama.cpp` router preset (`32K` `q4_0` KV + loop-pinned `-ot`) |
| [`configs/pi.models.example.json`](configs/pi.models.example.json) | Sanitized `pi` client config (`32768` context + `thinkingLevelMap`) |
| [`SMOKE_TEST_SUITE.md`](SMOKE_TEST_SUITE.md) | 3-prompt Windows PowerShell smoke suite & pass/fail rubric |
| [`scripts/upgrade_llama_cpp.ps1`](scripts/upgrade_llama_cpp.ps1) | Mainline `b12917` Windows Vulkan installer with rollback backup |
| [`scripts/download_inkling.py`](scripts/download_inkling.py) | 12-worker resumable Hugging Face downloader + SHA-256 check |
| [`scripts/inspect_inkling_tensors.py`](scripts/inspect_inkling_tensors.py) | Prints exact VRAM vs. DDR4 byte splits for any Inkling/Caveling GGUF |
| [`scripts/launch_inkling.ps1`](scripts/launch_inkling.ps1) | Standalone `llama-server` launcher (defaults to `Caveling-2-Mini-NVFP4` + DSpark `n-max 2`, `32K` `q4_0` KV) |
| [`scripts/serve_spec010.ps1`](scripts/serve_spec010.ps1) | Parameterized `b12917` + DSpark benchmark launcher |
| [`colab/spec011_forge.py`](colab/spec011_forge.py) | Custom Caveling QAD forge script (runs on Colab T4/L4) |
| [`colab/SPEC011_Caveling2_Colab_QAD.ipynb`](colab/SPEC011_Caveling2_Colab_QAD.ipynb) | One-click Colab launcher notebook |
| [`colab/run_spec003_gates.py`](colab/run_spec003_gates.py) | 20-prompt held-out coding/tool/JSON test runner |
| [`reports/`](reports/) | All raw `llama-bench` outputs, VRAM CSVs, and post-run reports |
| [`specs/`](specs/) | Frozen pre-run test specs and append-only result logs |
