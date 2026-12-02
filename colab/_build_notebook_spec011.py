"""Build the 1-cell SPEC011_Caveling2_Colab_QAD.ipynb launcher (zero copy-paste).

Defaults: --canary (8 steps/layer, T4/L4-class) with --profile spec011
(forges caveman-so/caveling-2-mini and exports both BF16-attention and Q8_0-attention
Q4G32/Q2G32 GGUFs in a single Colab session).
"""

from __future__ import annotations

import json
from pathlib import Path

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# SPEC-011 - Hammer-Forged Caveling-2-Mini (1-Click Launcher)\n",
            "\n",
            "All logic lives in `Gemini_Research_Bridge/spec011_forge.py` (forked from `spec009_forge.py`;\n",
            "targets `caveman-so/caveling-2-mini`, verified locally on SANDBOX at 0 CU).\n",
            "\n",
            "1. **Runtime -> Change runtime type** -> **T4 GPU** or **L4 GPU** (or **A100** if available).\n",
            "2. Pick `MODE` below (`--canary` = ~2-4 CU, 8 steps/layer; `--full` = ~17 CU, 40 steps/layer).\n",
            "3. Click **Play** on the single cell below (approve the Google Drive popup).\n",
            "4. Expect: GPU banner -> ~19.5 GB HF pull -> vision tower offload -> 24-layer QAD forge\n",
            "   -> sharded BF16 save -> BF16 GGUF convert -> 2 quantize passes (`BF16Attn` ~11.8 GiB +\n",
            "   `Q8Attn` ~11.1 GiB) -> copies to `Gemini_Research_Bridge/SPEC011_Caveling2_QAD/`.\n",
            "5. When it prints **`ALL DONE`**, click **Runtime -> Disconnect and delete runtime**\n",
            "   IMMEDIATELY - CU billing continues until you disconnect.\n",
            "\n",
            "**Before launching:** make sure Google Drive has **~25 GB free** (two GGUFs + manifest),\n",
            "and that `calibration_corpus_seed6700.jsonl` is still in `Gemini_Research_Bridge/`.\n",
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "MODE = \"--canary\"  # Switch to \"--full\" for 40 steps/layer (~17 CU out of 180+ CU)\n",
            "PROFILE = \"--profile spec011\"  # exports BF16Attn (168 tuned attn lossless) + Q8Attn control\n",
            "\n",
            "import subprocess, sys\n",
            "from google.colab import drive\n",
            "drive.mount(\"/content/drive\")\n",
            "\n",
            "subprocess.run([\n",
            "    sys.executable, \"-m\", \"pip\", \"install\", \"-q\", \"-U\",\n",
            "    \"huggingface_hub\", \"safetensors\", \"accelerate\", \"gguf\", \"sentencepiece\", \"protobuf\",\n",
            "    \"https://github.com/huggingface/transformers/archive/refs/heads/main.zip\",\n",
            "], check=True)\n",
            "\n",
            "!python -u /content/drive/MyDrive/Gemini_Research_Bridge/spec011_forge.py {MODE} {PROFILE}\n",
        ],
    },
]

nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11.0"},
        "accelerator": "GPU",
        "colab": {"gpuType": "L4", "machine_shape": "hm"},
    },
    "cells": cells,
}

out_path = Path(__file__).resolve().parent / "SPEC011_Caveling2_Colab_QAD.ipynb"
out_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
print(f"Wrote 1-cell launcher -> {out_path} ({out_path.stat().st_size:,} B)")
