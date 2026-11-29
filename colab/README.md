# SPEC-003 — Hammer-Forged Inkling-2-Mini Colab QAD Kit

Plain-English runbook for a first-time Google Colab run (`SEED = 6700`).

## Files in This Folder
- **`SPEC003_Inkling2_Colab_QAD.ipynb`** — Turnkey Colab notebook (A100 80 GB + High-RAM).
- **`build_calibration_corpus.py`** — Generates deterministic `SEED = 6700` QAD training prompts + the 20-prompt held-out `pi` smoke test (`data/`).
- **`run_spec003_gates.py`** — Runs SANDBOX Gates **G1** (VRAM residency `<= 11.5 GiB`, `0` shared spillover), **G2** (`>= 95%` 20-prompt `pi` tool/code fidelity), and **G3** (`>= 35 tok/s` Vulkan decode).

## Step-by-Step: Your First Colab Run

### 1. Upload Two Small Files to Google Drive (`Gemini_Research_Bridge`)
Upload these two tiny files (~2 MB total) into your `Gemini_Research_Bridge` folder on Google Drive:
1. `SPEC003_Inkling2_Colab_QAD.ipynb`
2. `data/calibration_corpus_seed6700.jsonl`

*(Do **not** upload the 19.5 GB Inkling model — Colab pulls it straight from Hugging Face in ~1–2 minutes.)*

### 2. Open the Notebook in Google Colab
1. Double-click `SPEC003_Inkling2_Colab_QAD.ipynb` in Google Drive → **Open with Google Colaboratory**.
2. Top menu: **Runtime → Change runtime type** → select **A100 GPU** and toggle **High-RAM** ON → **Save**.

### 3. Run the 10-Minute Canary First (~1.5 CU)
1. In **Cell 1**, confirm `CANARY_MODE = True` (default).
2. Click **Runtime → Run all** (approve the Google Drive mount popup).
3. Watch it verify: A100 80 GB detected → 19.5 GB HF pull → vision tower stripped → 12+8 QAD steps with dropping KL loss → `--dry-run` exact GiB table → GGUF export to `Gemini_Research_Bridge/SPEC003_Inkling2_QAD/`.
4. When it prints `ALL DONE`, click **Runtime → Disconnect and delete runtime**.

### 4. Run the Full ~17 CU Forge
1. Once the Canary looks clean, flip `CANARY_MODE = False` in **Cell 1** and run again (~2.25 hr).
2. Download the finished GGUFs from `Gemini_Research_Bridge/SPEC003_Inkling2_QAD/` to `C:\models\`.
3. **Always** click **Runtime → Disconnect and delete runtime** when finished.

### 5. Run Gates G1–G3 on `SANDBOX`

> **Current state (`observed`, 2026-11-29):** G2 tool-call fidelity passes (10/10 valid JSON
> calls) but strict prompt tie is 80%, G3 sits at 18.51 tok/s against a 35 tok/s gate, and
> **G1 has only ever been measured at `-c 8192`** — the 32K residency gate is unmeasured.
> Full scoreboard: [`reports/SPEC003_STATUS_2026-11-29.md`](../reports/SPEC003_STATUS_2026-11-29.md).
```powershell
llama-server.exe -m C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf -ngl 99 -c 32768 --cache-type-k q8_0 --cache-type-v q8_0 --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080
```
In a second PowerShell window:
```powershell
uv run python C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\colab\run_spec003_gates.py --base-url http://127.0.0.1:8080 --label Q4G32-Q2G32
```
