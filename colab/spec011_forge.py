"""
SPEC-011 Caveling Forge - Hammer-Forged Caveling-2-Mini (Q4_G32 / Q2_G32) preserving 168 BF16 attention tensors
placed in ONE rounding step from the forged BF16 intermediate (no requantize stacking).
Forked from spec003_forge.py (frozen provenance of the shipped build; that file stays untouched).

SPEC009 profile exports (per the frozen spec specs/SPEC009-CLEAN-FORGE/TEST_SPEC.md):
  1. Inkling-2-Mini-SPEC009-CleanS2-Q4G32-Q2G32.gguf - experts identical to shipped recipe
     (core q4_0/q4_0, outer q2_0), emb/out Q4_K, trailing Q4_K (attention/dense rule mix).
     Serve-side cell C1: no -ot, -ub 128. Comparison target: SPEC008 S3 (stacked, 13/20).
  2. Inkling-2-Mini-SPEC009-CleanS1-OutQ4K.gguf - bonus single-lever control: experts identical,
     emb/out Q4_K, trailing Q8_0 (attention kept, as shipped). Comparison target: SPEC008 S1
     (stacked, 11/20). Both files land in Gemini_Research_Bridge/SPEC009_Inkling2_QAD/.

Single-file, zero-copy-paste, low-RAM (< 26 GB System RAM, < 10 GB VRAM) script
verified end-to-end locally on SANDBOX (0 CU) with CPU + Disk offload.

Usage:
  Local 0-CU verification on SANDBOX (tests CPU + Disk offload roundtrip):
    uv run --python 3.12 --with torch --with safetensors --with accelerate --with "transformers @ https://github.com/huggingface/transformers/archive/refs/heads/main.zip" python colab/spec011_forge.py --mock-test --profile spec011

  Colab (single cell):
    !python -u /content/drive/MyDrive/Gemini_Research_Bridge/spec011_forge.py --canary --profile spec011
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.nn.utils.parametrize as parametrize
from accelerate.utils import offload_weight


SEED = 6700
HF_MODEL_ID = "caveman-so/caveling-2-mini"
BRIDGE_ROOT = Path("/content/drive/MyDrive/Gemini_Research_Bridge")
CAVELING_ATTN_SUFFIXES = (
    "attn_gate.weight",
    "attn_k.weight",
    "attn_output.weight",
    "attn_q.weight",
    "attn_rel.weight",
    "attn_sink_proj.weight",
    "attn_v.weight",
)


def lock_seed(seed: int = SEED) -> None:
    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


class FakeQuantG32(nn.Module):
    """Autograd-native Straight-Through Estimator (STE) symmetric group_size=32 fake quantizer.
    Uses 4-level centered uniform quantization ({-1.5, -0.5, +0.5, +1.5}) for 2-bit and
    symmetric [-qmax, +qmax] for >=3-bit. Works cleanly on 3D [E, out, in] expert tensors.
    """

    def __init__(self, bits: int):
        super().__init__()
        self.bits = bits
        self.enabled = True

    def forward(self, w: torch.Tensor) -> torch.Tensor:
        if not self.enabled or w.shape[-1] % 32 != 0:
            return w
        orig_shape = w.shape
        with torch.no_grad():
            w_g = w.detach().reshape(-1, 32)
            if self.bits == 2:
                scale = w_g.abs().amax(dim=-1, keepdim=True).clamp_(min=1e-6).div_(1.5)
                w_q = w_g.div(scale)
                w_q.sub_(0.5).round_().clamp_(-2.0, 1.0).add_(0.5).mul_(scale)
            else:
                qmax = float((1 << (self.bits - 1)) - 1)
                scale = w_g.abs().amax(dim=-1, keepdim=True).clamp_(min=1e-6).div_(qmax)
                w_q = w_g.div(scale)
                w_q.round_().clamp_(-qmax, qmax).mul_(scale)
            w_q = w_q.reshape(orig_shape)
        return w + (w_q - w.detach())


def build_low_ram_device_map(num_layers: int, cpu_layers: int) -> dict[str, str]:
    """Keep `cpu_layers` in CPU RAM and offload the rest + vision_tower to local SSD."""
    dmap: dict[str, str] = {
        "model.vision_tower": "disk",
        "model.language_model.embed_tokens": "cpu",
        "model.language_model.norm": "cpu",
        "model.language_model.final_input": "cpu",
        "model.language_model.message_input": "cpu",
        "lm_head": "cpu",
        "logit_softcap": "cpu",
    }
    for i in range(num_layers):
        dmap[f"model.language_model.layers.{i}"] = "cpu" if i < cpu_layers else "disk"
    return dmap


def get_lang_and_layers(model: nn.Module):
    if hasattr(model, "model") and hasattr(model.model, "language_model"):
        lang = model.model.language_model
        return lang, lang.layers
    if hasattr(model, "language_model"):
        lang = model.language_model
        return lang, lang.layers
    raise RuntimeError(f"Unexpected model structure: {type(model)}")


def _prepare_mlp_for_device(mod: nn.Module, device: torch.device) -> list[tuple[nn.Module, bool, object]]:
    """Materialize any disk-offloaded leaf submodules, pause auto-eviction, and point
    accelerate's AlignDevicesHook.execution_device at `device` so inputs are NOT moved back to CPU!
    """
    saved_hooks = []
    for sub in mod.modules():
        hook = getattr(sub, "_hf_hook", None)
        if hook is None:
            continue
        was_offload = bool(getattr(hook, "offload", False))
        prev_exec = getattr(hook, "execution_device", None)
        if was_offload:
            hook.pre_forward(sub)
            hook.offload = False
        if hasattr(hook, "execution_device"):
            hook.execution_device = device
        saved_hooks.append((sub, was_offload, prev_exec))
    return saved_hooks


def _restore_mlp_hooks(
    experts: nn.Module,
    saved_hooks: list[tuple[nn.Module, bool, object]],
    offload_dir: Path | None,
) -> None:
    """Persist forged expert weights back into accelerate's disk offload index and restore hooks."""
    exp_hook = getattr(experts, "_hf_hook", None)
    was_exp_offloaded = any(sub is experts and was_off for sub, was_off, _ in saved_hooks)
    if was_exp_offloaded and exp_hook is not None and getattr(exp_hook, "weights_map", None) is not None and offload_dir is not None:
        wmap = exp_hook.weights_map
        idx = wmap.dataset.index
        for pname in ("gate_up_proj", "down_proj"):
            full_key = f"{wmap.prefix}{pname}"
            t = getattr(experts, pname).detach().to("cpu")
            offload_weight(t, full_key, str(offload_dir), idx)
    for sub, was_offload, prev_exec in saved_hooks:
        hook = sub._hf_hook
        if hasattr(hook, "execution_device"):
            hook.execution_device = prev_exec
        if was_offload:
            hook.offload = True
            hook.post_forward(sub, None)


def capture_mlp_inputs(
    model: nn.Module,
    layers: nn.ModuleList,
    token_batches: list[torch.Tensor],
    max_per_layer: int,
) -> dict[int, list[torch.Tensor]]:
    """Run real Inkling2Loop forward pass using accelerate's built-in CPU/disk streaming
    to capture exact layer.mlp inputs across all layers AND all 3 core loop passes.
    """
    mlp_inputs: dict[int, list[torch.Tensor]] = {i: [] for i in range(len(layers))}
    hooks = []
    for lidx, layer in enumerate(layers):
        def _make_cap(idx):
            def _cap(mod, args):
                x = args[0] if isinstance(args, tuple) else args
                if len(mlp_inputs[idx]) < max_per_layer:
                    mlp_inputs[idx].append(x.detach().to("cpu"))
            return _cap
        hooks.append(layer.mlp.register_forward_pre_hook(_make_cap(lidx)))

    model.eval()
    t0 = time.time()
    with torch.no_grad():
        for i, ids in enumerate(token_batches):
            _ = model(input_ids=ids, use_cache=False)
            if (i + 1) % max(1, len(token_batches) // 4) == 0 or (i + 1) == len(token_batches):
                print(f"  [Capture] {i+1}/{len(token_batches)} prompts ({time.time()-t0:.1f}s)", flush=True)

    for h in hooks:
        h.remove()
    gc.collect()
    return mlp_inputs


def forge_all_layers(
    layers: nn.ModuleList,
    mlp_inputs: dict[int, list[torch.Tensor]],
    core_start: int,
    core_end: int,
    outer_bits: int,
    steps_per_layer: int,
    lr: float,
    ckpt_dir: Path,
    device: torch.device,
    offload_dir: Path | None = None,
    profile: str = "current",
) -> list[dict]:
    """Blockwise STE QAD on Inkling2LoopSparseMoeBlock (gate_up_proj + down_proj).
    Supports CPU-resident AND disk-offloaded layers with < 26 GB System RAM and < 10 GB VRAM.
    """
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    stats = []
    t_all = time.time()

    for lidx, layer in enumerate(layers):
        is_core = core_start <= lidx < core_end
        if profile == "minfit":
            # gate_up is 2304-wide (divisible by 256, so q3_K works); ffn_down_exps is
            # 1152-wide and only accepts 32-block types, so 2-bit is the only step down.
            # Reasoning: reports/MEMORY_LEDGER_2026-11-29.md section 5.
            gu_bits, dn_bits = (3, 2) if is_core else (outer_bits, outer_bits)
        elif profile == "trim":
            # same, but the looped core keeps 4-bit on down: 2-bit there collapsed tool
            # calling to 3/20 in the 2026-11-29 probe (reports/PROBE86_RESULTS_2026-11-29.md).
            gu_bits, dn_bits = (3, 4) if is_core else (outer_bits, outer_bits)
        else:
            gu_bits = dn_bits = 4 if is_core else outer_bits
        bits = max(gu_bits, dn_bits)
        bits_label = f"Q{gu_bits}" if gu_bits == dn_bits else f"Q{gu_bits}/Q{dn_bits}"
        ckpt_tag = f"q{gu_bits}" if gu_bits == dn_bits else f"q{gu_bits}dn{dn_bits}"
        layer_ckpt = ckpt_dir / f"layer_{lidx:02d}_{ckpt_tag}.pt"
        mlp = layer.mlp
        xs = mlp_inputs.get(lidx, [])
        if not xs:
            print(f"[Layer {lidx:02d}] No MLP activations captured; skipping.", flush=True)
            continue

        # Materialize from disk if offloaded, repoint accelerate hooks to GPU, move ONLY this MLP onto GPU
        saved_hooks = _prepare_mlp_for_device(mlp, device)
        mlp.to(device)
        mlp.eval()

        if layer_ckpt.exists():
            print(f"[Layer {lidx:02d}/{len(layers)-1} | {bits_label}_G32] Resuming from checkpoint {layer_ckpt.name}", flush=True)
            saved = torch.load(layer_ckpt, map_location=device, weights_only=True)
            mlp.experts.load_state_dict(saved, strict=False)
            stats.append({"layer": lidx, "bits": gu_bits, "down_bits": dn_bits, "resumed": True})
        else:
            teacher_outs = []
            with torch.no_grad():
                for x_cpu in xs:
                    y_t = mlp(x_cpu.to(device))
                    teacher_outs.append(y_t.detach().to("cpu"))

            for p in mlp.parameters():
                p.requires_grad_(False)
            experts = mlp.experts
            experts.gate_up_proj.requires_grad_(True)
            experts.down_proj.requires_grad_(True)

            parametrize.register_parametrization(experts, "gate_up_proj", FakeQuantG32(gu_bits))
            parametrize.register_parametrization(experts, "down_proj", FakeQuantG32(dn_bits))

            def eval_layer_loss() -> float:
                tot = 0.0
                with torch.no_grad():
                    for x_cpu, yt_cpu in zip(xs, teacher_outs):
                        y_s = mlp(x_cpu.to(device)).float()
                        y_t = yt_cpu.to(device).float()
                        mse = F.mse_loss(y_s, y_t) / y_t.pow(2).mean().clamp(min=1e-6)
                        cos = 1.0 - F.cosine_similarity(
                            y_s.reshape(-1, y_s.shape[-1]), y_t.reshape(-1, y_t.shape[-1]), dim=-1
                        ).mean()
                        tot += (mse + 0.5 * cos).item()
                return tot / len(xs)

            loss_start = eval_layer_loss()
            # Keep backup in CPU RAM (plenty of free RAM) so T4 15 GB VRAM stays ~7.5 GiB!
            orig_state = {
                "gate_up_proj": experts.parametrizations.gate_up_proj.original.detach().to("cpu", copy=True),
                "down_proj": experts.parametrizations.down_proj.original.detach().to("cpu", copy=True),
            }

            trainable = [p for p in experts.parameters() if p.requires_grad]
            layer_lr = lr * (0.35 if min(gu_bits, dn_bits) >= 4 else 1.0)
            opt = torch.optim.AdamW(trainable, lr=layer_lr, eps=1e-4, weight_decay=0.0)

            t0 = time.time()
            for step in range(1, steps_per_layer + 1):
                idx = (lidx * 31 + step) % len(xs)
                x = xs[idx].to(device)
                y_t = teacher_outs[idx].to(device).float()

                y_s = mlp(x).float()
                mse = F.mse_loss(y_s, y_t) / y_t.pow(2).mean().clamp(min=1e-6)
                cos = 1.0 - F.cosine_similarity(
                    y_s.reshape(-1, y_s.shape[-1]),
                    y_t.reshape(-1, y_t.shape[-1]),
                    dim=-1,
                ).mean()
                loss = mse + 0.5 * cos

                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(trainable, 0.5)
                opt.step()

            loss_end = eval_layer_loss()
            reverted = False
            if loss_end > loss_start:
                experts.parametrizations.gate_up_proj.original.data.copy_(orig_state["gate_up_proj"].to(device))
                experts.parametrizations.down_proj.original.data.copy_(orig_state["down_proj"].to(device))
                loss_end = loss_start
                reverted = True
            del orig_state

            parametrize.remove_parametrizations(experts, "gate_up_proj", leave_parametrized=False)
            parametrize.remove_parametrizations(experts, "down_proj", leave_parametrized=False)
            for p in mlp.parameters():
                p.requires_grad_(False)

            dt = time.time() - t0
            vram_peak = (torch.cuda.max_memory_allocated() / (1024**3)) if device.type == "cuda" else 0.0
            tag = " [REVERTED]" if reverted else ""
            print(
                f"[Layer {lidx:02d}/{len(layers)-1} | {'CORE' if is_core else 'OUTER'} {bits_label}_G32 | "
                f"n_act={len(xs)}] loss {loss_start:.5f} -> {loss_end:.5f}{tag} | {dt:.1f}s | peak VRAM {vram_peak:.2f} GiB",
                flush=True,
            )

            torch.save(
                {
                    "gate_up_proj": experts.gate_up_proj.detach().to("cpu"),
                    "down_proj": experts.down_proj.detach().to("cpu"),
                },
                layer_ckpt,
            )
            stats.append(
                {
                    "layer": lidx,
                    "bits": gu_bits,
                    "down_bits": dn_bits,
                    "core": is_core,
                    "n_act": len(xs),
                    "loss_start": round(loss_start, 6),
                    "loss_end": round(loss_end, 6),
                    "reverted": reverted,
                    "sec": round(dt, 2),
                }
            )
            del opt, teacher_outs

        # Move back to CPU, write back to SSD if disk-offloaded, and restore accelerate hooks
        mlp.to("cpu")
        _restore_mlp_hooks(mlp.experts, saved_hooks, offload_dir)
        if device.type == "cuda":
            torch.cuda.empty_cache()
        mlp_inputs[lidx].clear()
        gc.collect()

    print(f"Forged all {len(layers)} layers in {(time.time()-t_all)/60.0:.2f} min.", flush=True)
    return stats


def run_mock_test(profile: str = "current") -> None:
    """0-CU end-to-end verification on SANDBOX testing CPU + Disk offload, 3x loop, STE QAD,
    writeback to offload_folder, checkpoint resume, and sharded save_pretrained!
    """
    from transformers import AutoModelForImageTextToText
    from transformers.models.inkling2_loop.configuration_inkling2_loop import (
        Inkling2LoopConfig,
        Inkling2LoopTextConfig,
    )
    from transformers.models.inkling2_loop.modeling_inkling2_loop import Inkling2LoopForConditionalGeneration

    print("=== SPEC-003 LOCAL 0-CU MOCK TEST (CPU + Disk Offload + Real Inkling2Loop) ===", flush=True)
    lock_seed(SEED)
    device = torch.device("cpu")
    tmp_dir = Path(tempfile.mkdtemp(prefix="spec003_mock_"))

    try:
        text_cfg = Inkling2LoopTextConfig(
            vocab_size=256,
            unpadded_vocab_size=256,
            hidden_size=64,
            num_hidden_layers=4,
            num_attention_heads=4,
            num_key_value_heads=2,
            head_dim=16,
            swa_head_dim=16,
            swa_num_attention_heads=4,
            swa_num_key_value_heads=2,
            sliding_window_size=32,
            d_rel=4,
            rel_extent=32,
            local_layer_ids=[0, 1, 2],
            n_layers_per_attn_res_block=1,
            n_routed_experts=4,
            num_experts_per_tok=2,
            intermediate_size=32,
            moe_intermediate_size=32,
            loop_config={"core_start": 1, "core_end": 3, "num_passes": 3, "gate_rank": 8, "is_varloop": False},
            dtype="bfloat16",
        )
        cfg = Inkling2LoopConfig(
            text_config=text_cfg,
            vision_config={
                "model_type": "inkling2_vision",
                "text_hidden_size": 64,
                "hidden_size": 32,
                "num_hidden_layers": 1,
                "num_attention_heads": 4,
            },
        )
        m0 = Inkling2LoopForConditionalGeneration(cfg)
        for name, p in m0.named_parameters():
            if "gate." not in name and "norm" not in name and "query" not in name and "clip" not in name:
                p.data = p.data.to(torch.bfloat16)
        m0.save_pretrained(tmp_dir / "src", safe_serialization=True)
        del m0

        # Reload with 50/50 CPU + Disk offload (layers 0-1 CPU, layers 2-3 + vision_tower Disk)
        offload_dir = tmp_dir / "offload"
        dmap = build_low_ram_device_map(num_layers=4, cpu_layers=2)
        model = AutoModelForImageTextToText.from_pretrained(
            tmp_dir / "src",
            dtype=torch.bfloat16,
            device_map=dmap,
            offload_folder=str(offload_dir),
            low_cpu_mem_usage=True,
        )
        _, layers = get_lang_and_layers(model)
        assert layers[0].mlp.experts.gate_up_proj.device.type == "cpu"
        assert layers[2].mlp.experts.gate_up_proj.device.type == "meta"

        token_batches = [torch.randint(1, 250, (1, 16)) for _ in range(4)]
        mlp_inputs = capture_mlp_inputs(model, layers, token_batches, max_per_layer=20)
        assert len(mlp_inputs[0]) == 4 and len(mlp_inputs[1]) == 12 and len(mlp_inputs[2]) == 12
        print(f"Captured activations: L0(cpu)={len(mlp_inputs[0])}, L1(cpu,3x)={len(mlp_inputs[1])}, L2(disk,3x)={len(mlp_inputs[2])}")

        stats = forge_all_layers(
            layers=layers,
            mlp_inputs=mlp_inputs,
            core_start=1,
            core_end=3,
            outer_bits=2,
            steps_per_layer=20,
            lr=3e-4,
            ckpt_dir=tmp_dir / "ckpts",
            device=device,
            offload_dir=offload_dir,
            profile=profile,
        )
        for s in stats:
            assert s["loss_end"] <= s["loss_start"], f"Layer {s['layer']} regressed: {s}"
            if not s["core"]:
                assert s["loss_end"] < s["loss_start"] * 0.7, f"Outer Q2 layer {s['layer']} did not heal: {s}"

        # Verify sharded save_pretrained persists BOTH CPU-resident and disk-offloaded forged layers!
        out_dir = tmp_dir / "forged_hf"
        model.save_pretrained(out_dir, safe_serialization=True, max_shard_size="2MB")
        m_reloaded = AutoModelForImageTextToText.from_pretrained(out_dir, dtype=torch.bfloat16, device_map="cpu")
        saved_l3 = torch.load(tmp_dir / "ckpts/layer_03_q2.pt", map_location="cpu", weights_only=True)
        diff = (m_reloaded.model.language_model.layers[3].mlp.experts.gate_up_proj - saved_l3["gate_up_proj"]).abs().max().item()
        assert diff == 0.0, f"Disk-offloaded Layer 3 forged weights did not persist! diff={diff}"
        print(f"Sharded save & reload verified: disk-offloaded Layer 3 max_abs_diff={diff:.6f}")
        print("LOCAL 0-CU MOCK TEST (CPU + DISK OFFLOAD): 100% PASS!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def ensure_llama_quantize() -> tuple[Path, Path]:
    llama_dir = Path("/content/llama.cpp")
    quant_bin = llama_dir / "build/bin/llama-quantize"
    convert_py = llama_dir / "convert_hf_to_gguf.py"
    if not llama_dir.exists():
        subprocess.run(["git", "clone", "--depth", "1", "https://github.com/ggml-org/llama.cpp.git", str(llama_dir)], check=True)
    if not quant_bin.exists():
        subprocess.run(["cmake", "-B", str(llama_dir / "build"), str(llama_dir), "-DGGML_CUDA=OFF", "-DLLAMA_BUILD_TESTS=OFF"], check=True)
        subprocess.run(["cmake", "--build", str(llama_dir / "build"), "--target", "llama-quantize", "-j", str(os.cpu_count() or 8)], check=True)
    return convert_py, quant_bin


def export_ggufs(merged_hf_dir: Path, run_dir: Path, mode_tag: str, profile: str = "current") -> dict:
    convert_py, quant_bin = ensure_llama_quantize()
    bf16_gguf = Path("/content/work/Caveling-2-Mini-Forged-BF16.gguf")
    print("\nConverting forged BF16 checkpoint -> intermediate BF16 GGUF...", flush=True)
    subprocess.run([sys.executable, str(convert_py), str(merged_hf_dir), "--outfile", str(bf16_gguf), "--outtype", "bf16"], check=True)

    if profile == "minfit":
        emb_type = "Q4_K"
        exports = [
            ("Inkling-2-Mini-MinFit-Q3G32-Q2G32.gguf", "q3_k", "q2_0", "q2_0", "q4_K"),
        ]
    elif profile == "trim":
        # core gate_up drops to q3_K (2304-wide, 256-block OK); core down stays q4_0
        # because 1152-wide cannot take a 256-block type; outer + emb trim to Q4_K.
        emb_type = "Q4_K"
        exports = [
            ("Inkling-2-Mini-Trim-Q3G32-Q4G32.gguf", "q3_k", "q4_0", "q2_0", "q4_K"),
        ]
    elif profile == "spec011":
        # SPEC011 Caveling forge: preserves all 168 fine-tuned attention projections
        # untouched in BF16 in the primary export, plus a Q8_0-attention control
        # export (matching the shipped 11.11 GiB recipe) from the same BF16 forge.
        emb_type = "Q6_K"
        exports = [
            ("Caveling-2-Mini-SPEC011-BF16Attn-Q4G32-Q2G32.gguf", "q4_0", "q4_0", "q2_0", "Q8_0", True),
            ("Caveling-2-Mini-SPEC011-Q8Attn-Q4G32-Q2G32.gguf", "q4_0", "q4_0", "q2_0", "Q8_0", False),
        ]
    elif profile == "spec009":
        # SPEC009 clean-S2: same expert recipe as shipped, but emb/out Q4_K and
        # attention/dense at the S2 rule mix, both placed in ONE rounding step
        # from the forged BF16 intermediate (SPEC008's S2/S3 were stacked
        # requantizes of the shipped Q6_K/Q8_0 tensors). CleanS1 keeps trailing
        # Q8_0 (attention untouched) as the single-lever control.
        emb_type = "Q4_K"
        exports = [
            ("Inkling-2-Mini-SPEC009-CleanS2-Q4G32-Q2G32.gguf", "q4_0", "q4_0", "q2_0", "Q4_K"),
            ("Inkling-2-Mini-SPEC009-CleanS1-OutQ4K.gguf", "q4_0", "q4_0", "q2_0", "Q8_0"),
        ]
    else:
        emb_type = "Q6_K"
        exports = [
            ("Inkling-2-Mini-Q4G32-Q3G32.gguf", "q4_0", "q4_0", "q3_k", "Q8_0"),
            ("Inkling-2-Mini-Q4G32-Q2G32.gguf", "q4_0", "q4_0", "q2_0", "Q8_0"),
            ("Inkling-2-Mini-Q3KS-Q2K-Safe12GB.gguf", "q3_k", "q3_k", "q2_k", "Q8_0"),
        ]
    manifest = {}
    for entry in exports:
        if len(entry) == 6:
            fname, core_gu, core_dn, outer_q, base_q, keep_bf16_attn = entry
        else:
            fname, core_gu, core_dn, outer_q, base_q = entry
            keep_bf16_attn = False
        tt_path = Path(f"/content/work/tt_{fname}.txt")
        lines = []
        for layer in range(24):
            is_core = 6 <= layer <= 17
            gu = core_gu if is_core else outer_q
            dn = core_dn if is_core else outer_q
            lines.append(f"blk.{layer}.ffn_gate_up_exps.weight={gu}")
            lines.append(f"blk.{layer}.ffn_down_exps.weight={dn}")
            if keep_bf16_attn:
                for suf in CAVELING_ATTN_SUFFIXES:
                    lines.append(f"blk.{layer}.{suf}=bf16")
        tt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        local_out = Path(f"/content/work/{fname}")
        drive_out = run_dir / fname
        print(f"\n=== Dry-run size check: {fname} (core {core_gu}/{core_dn}, outer={outer_q}, emb={emb_type}) ===", flush=True)
        subprocess.run(
            [str(quant_bin), "--dry-run", "--token-embedding-type", emb_type, "--output-tensor-type", emb_type,
             "--tensor-type-file", str(tt_path), str(bf16_gguf), str(local_out), base_q],
            check=True,
        )
        print(f"Quantizing -> {local_out} ...", flush=True)
        subprocess.run(
            [str(quant_bin), "--token-embedding-type", emb_type, "--output-tensor-type", emb_type,
             "--tensor-type-file", str(tt_path), str(bf16_gguf), str(local_out), base_q],
            check=True,
        )
        sz_gib = local_out.stat().st_size / (1024**3)
        h = hashlib.sha256()
        with local_out.open("rb") as f:
            while chunk := f.read(8 * 1024 * 1024):
                h.update(chunk)
        sha = h.hexdigest()
        print(f"Copying {fname} ({sz_gib:.2f} GiB) -> {drive_out}", flush=True)
        shutil.copy2(local_out, drive_out)
        manifest[fname] = {"size_gib": round(sz_gib, 3), "sha256": sha, "core": f"{core_gu}/{core_dn}", "outer": outer_q, "emb": emb_type, "profile": profile}

    (run_dir / f"export_manifest_{mode_tag}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def run_colab_forge(canary: bool, profile: str = "current") -> None:
    os.environ["HF_XET_HIGH_PERFORMANCE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

    assert torch.cuda.is_available(), "No GPU attached! Pick L4 or A100 + High-RAM."
    gpu_name = torch.cuda.get_device_name(0)
    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
    print(f"GPU: {gpu_name} ({vram_gb:.1f} GiB VRAM) | CANARY={canary} | SEED={SEED}", flush=True)

    lock_seed(SEED)
    run_dir = BRIDGE_ROOT / ("SPEC011_Caveling2_QAD" if profile == "spec011" else ("SPEC009_Inkling2_QAD" if profile == "spec009" else "SPEC003_Inkling2_QAD"))
    run_dir.mkdir(parents=True, exist_ok=True)
    work_dir = Path("/content/work")
    work_dir.mkdir(parents=True, exist_ok=True)
    offload_dir = work_dir / "offload"
    offload_dir.mkdir(parents=True, exist_ok=True)

    from huggingface_hub import snapshot_download
    from transformers import AutoModelForImageTextToText, AutoTokenizer

    local_hf = work_dir / "caveling2_hf"
    print(f"Fetching {HF_MODEL_ID} -> {local_hf}...", flush=True)
    snapshot_download(repo_id=HF_MODEL_ID, local_dir=str(local_hf), ignore_patterns=["mtp.safetensors", "*.png", "*.jpg"])

    tokenizer = AutoTokenizer.from_pretrained(str(local_hf), trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Keep only 10 layers (~20 GB) in CPU RAM; offload 14 layers + vision_tower to 235 GB SSD!
    # Keeps System RAM ~23 GB / 53 GB (zero chance of SIGKILL OOM).
    dmap = build_low_ram_device_map(num_layers=24, cpu_layers=10)
    print("Loading Inkling-2-Mini BF16 with low-RAM CPU+SSD split (10 CPU / 14 SSD / vision->SSD)...", flush=True)
    model = AutoModelForImageTextToText.from_pretrained(
        str(local_hf),
        dtype=torch.bfloat16,
        device_map=dmap,
        offload_folder=str(offload_dir),
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )
    _, layers = get_lang_and_layers(model)
    print(f"Verified {len(layers)} decoder layers (L0..9 CPU, L10..23 SSD).", flush=True)

    corpus_path = BRIDGE_ROOT / "calibration_corpus_seed6700.jsonl"
    samples = [json.loads(l)["text"] for l in corpus_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    random.Random(SEED).shuffle(samples)

    n_prompts = 8 if canary else 64
    seq_len = 256 if canary else 512
    steps_per_layer = 8 if canary else 40
    mode_tag = "canary" if canary else "full"

    token_batches = [
        tokenizer(txt, return_tensors="pt", truncation=True, max_length=seq_len).input_ids
        for txt in samples[:n_prompts]
    ]
    act_cache = work_dir / f"mlp_inputs_{mode_tag}.pt"
    if act_cache.exists():
        print(f"Loading cached activations from {act_cache} (skips capture!)...", flush=True)
        mlp_inputs = torch.load(act_cache, map_location="cpu", weights_only=True)
    else:
        print(f"Capturing real activations for {n_prompts} prompts (seq_len={seq_len})...", flush=True)
        mlp_inputs = capture_mlp_inputs(model, layers, token_batches, max_per_layer=n_prompts * 3)
        torch.save(mlp_inputs, act_cache)
        print(f"Cached activations -> {act_cache}", flush=True)

    stats = forge_all_layers(
        layers=layers,
        mlp_inputs=mlp_inputs,
        core_start=6,
        core_end=18,
        outer_bits=2,
        steps_per_layer=steps_per_layer,
        lr=1.5e-4,
        ckpt_dir=run_dir / f"blockwise_layers_{mode_tag}",
        device=torch.device("cuda:0"),
        offload_dir=offload_dir,
        profile=profile,
    )
    (run_dir / f"forge_stats_{mode_tag}.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")

    merged_hf = work_dir / "caveling2_forged_bf16"
    print(f"Saving sharded forged BF16 model (4 GB shards) -> {merged_hf}...", flush=True)
    model.save_pretrained(str(merged_hf), safe_serialization=True, max_shard_size="4GB")
    tokenizer.save_pretrained(str(merged_hf))
    del model, mlp_inputs
    gc.collect()
    torch.cuda.empty_cache()

    manifest = export_ggufs(merged_hf, run_dir, mode_tag, profile)
    print("\n" + "=" * 72)
    print(f"ALL DONE ({mode_tag})! Exported GGUFs to {run_dir}:")
    print(json.dumps(manifest, indent=2))
    print("CLICK 'Runtime -> Disconnect and delete runtime' NOW TO STOP CU BILLING!")
    print("=" * 72, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="SPEC-003 Hammer-Forged Inkling-2-Mini QAD Engine")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--mock-test", action="store_true", help="Run 0-CU local end-to-end verification on SANDBOX")
    group.add_argument("--canary", action="store_true", help="Run ~10-15 min Canary forge on Colab GPU")
    group.add_argument("--full", action="store_true", help="Run full SPEC-003 forge on Colab GPU")
    parser.add_argument("--profile", choices=["spec011", "current", "minfit", "trim", "spec009"], default="spec011", help="current = shipped quant map; minfit = 8.6 GiB all-VRAM map (core gate_up q3_K, all down q2_0); trim = 9.7 GiB map (core gate_up q3_K, core down q4_0, emb Q4_K); spec009 = clean single-step S2 map (emb/out Q4_K, trailing Q4_K) + CleanS1 control export")
    args = parser.parse_args()

    if args.mock_test:
        run_mock_test(profile=args.profile)
    else:
        run_colab_forge(canary=args.canary, profile=args.profile)


if __name__ == "__main__":
    main()
