"""Build the 1-cell SPEC009_Inkling2_Colab_QAD.ipynb launcher (zero copy-paste).

Defaults: --canary (8 steps/layer - the shipped build's own provenance, T4-class)
with --profile spec009 (clean single-step S2 map + CleanS1 control export).
"""

from __future__ import annotations

import json
from pathlib import Path

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# SPEC-009 - Clean Forge Inkling-2-Mini (1-Click Launcher)\n",
            "\n",
            "All logic lives in `Gemini_Research_Bridge/spec009_forge.py` (forked from the frozen\n",
            "spec003_forge.py; verified locally on SANDBOX at 0 CU, mock test + map parity).\n",
            "\n",
            "1. **Runtime -> Change runtime type** -> **T4 GPU** or **L4 GPU** (both run the canary fine;\n",
            "   the shipped build was forged on a T4) - or **A100** if you get lucky. High-RAM optional for canary.\n",
            "2. Click **Play** on the single cell below (approve the Google Drive popup).\n",
            "3. Expect: GPU banner -> ~19.5 GB HF pull -> vision tower offload -> 24-layer QAD forge\n",
            "   (canary ~4-8 min on T4) -> sharded BF16 save -> BF16 GGUF convert -> 2 quantize passes\n",
            "   -> 2 GGUF copies (~10.6 + ~11.0 GiB) to `Gemini_Research_Bridge/SPEC009_Inkling2_QAD/`.\n",
            "4. When it prints **`ALL DONE`**, click **Runtime -> Disconnect and delete runtime**\n",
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
            "MODE = \"--canary\"  # Change to \"--full\" ONLY if the canary battery disappoints (40 steps/layer, ~10x forge time)\n",
            "PROFILE = \"--profile spec009\"  # clean single-step S2 map + CleanS1 control; do not change\n",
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
            "!python -u /content/drive/MyDrive/Gemini_Research_Bridge/spec009_forge.py {MODE} {PROFILE}\n",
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
        "colab": {"gpuType": "T4", "machine_shape": "hm"},
    },
    "cells": cells,
}

out_path = Path(__file__).resolve().parent / "SPEC009_Inkling2_Colab_QAD.ipynb"
out_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
print(f"Wrote 1-cell launcher -> {out_path} ({out_path.stat().st_size:,} B)")
