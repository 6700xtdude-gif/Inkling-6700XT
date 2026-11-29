"""Build the 1-cell SPEC003_Inkling2_Colab_QAD.ipynb launcher (zero copy-paste)."""

from __future__ import annotations

import json
from pathlib import Path

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# SPEC-003 — Hammer-Forged Inkling-2-Mini (1-Click Launcher)\n",
            "\n",
            "All logic lives in `Gemini_Research_Bridge/spec003_forge.py` (verified locally on `SANDBOX` at 0 CU).\n",
            "1. **Runtime → Change runtime type** → **L4 GPU** (or **A100**) + **High-RAM** → Save.\n",
            "2. Click **Play** on the single cell below (approve the Google Drive popup).\n",
            "3. When it prints **`ALL DONE`**, click **Runtime → Disconnect and delete runtime**.\n",
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "MODE = \"--canary\"  # Change to \"--full\" after the ~10-min canary passes\n",
            "PROFILE = \"--profile trim\"  # trim = 9.57 GiB all-VRAM map; minfit was rejected 3/20 on quality\n",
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
            "!python -u /content/drive/MyDrive/Gemini_Research_Bridge/spec003_forge.py {MODE} {PROFILE}\n",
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

out_path = Path(__file__).resolve().parent / "SPEC003_Inkling2_Colab_QAD.ipynb"
out_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
print(f"Wrote 1-cell launcher -> {out_path} ({out_path.stat().st_size:,} B)")
