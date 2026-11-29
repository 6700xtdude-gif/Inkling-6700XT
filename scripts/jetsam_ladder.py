"""Price a ladder of quant maps for fitting Inkling-2-Mini into 12 GB of VRAM.

Jetsam, not guesswork. Every rung is dry-run against a real GGUF with
`llama-quantize --dry-run`, which prints the exact payload size and any silent
tensor-type fallbacks. Costs 0 CU and no GPU time.

The hard structural constraint driving the whole ladder: `ffn_down_exps` is
1152-wide, and 1152 % 256 != 0, so no 256-block K-quant (q3_K/q4_K/q2_K) can be
applied to it. It silently falls back to a 32-block type. That means the looped
core's down projection is limited to q4_0 / q2_0 / q1_0 - there is no 3-bit
middle ground.

Usage:
    uv run python scripts/jetsam_ladder.py
    uv run python scripts/jetsam_ladder.py --base C:\\models\\other.gguf --out reports\\jetsam.json
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

ENGINE = Path(r"C:\llama.cpp\llama-quantize.exe")
DEFAULT_BASE = Path(r"C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf")
CORE = range(6, 18)  # inkling2_loop.loop.start=6, loop.end=18 (exclusive upper = 17)

# Card is 12,288 MiB physical; the Vulkan driver reports 12,272 MiB total.
# Measured overhead for a fully-resident 32K / ub128 / q4_0-KV load:
#   probe86 file 8.625 GiB -> 9.659 GiB total process  =>  +1.034 GiB
# That overhead is model metadata + KV + compute + host buffers.
MEASURED_OVERHEAD_GIB = 1.034
DRIVER_TOTAL_GIB = 12272 / 1024
SAFETY_GIB = 0.25

# name -> (core_gate_up, core_down, outer, embedding, output)
LADDER: dict[str, tuple[str, str, str, str, str]] = {
    # shipped reference: what we already have on disk
    "L0_shipped": ("q4_0", "q4_0", "q2_0", "Q4_K", "Q6_K"),
    # the user's spec: core Q4, outer Q2, then trim only the non-expert tail
    "L1_user_spec": ("q4_K", "q4_0", "q2_0", "Q4_K", "Q4_K"),
    # L1 but reinvest the attention/output savings into nothing - keep as control
    "L2_output_only": ("q4_0", "q4_0", "q2_0", "Q4_K", "Q4_K"),
    # the only structural step down available for the core: down goes 2-bit
    "L3_core_down_diet": ("q4_K", "q2_0", "q2_0", "Q4_K", "Q4_K"),
    # also drop the core's gate/up to 3-bit (this is what scored 3/20 on G2)
    "L4_core_minfit": ("q3_K", "q2_0", "q2_0", "Q4_K", "Q4_K"),
    # leave the looped core alone at Q4, throw the OUTER experts overboard instead
    "L5_outer_1bit": ("q4_K", "q4_0", "q1_0", "Q4_K", "Q4_K"),
    # outer 1-bit plus a cheaper output head
    "L6_outer_1bit_lean": ("q4_K", "q4_0", "q1_0", "Q3_K", "Q3_K"),
}

SIZE_RE = re.compile(r"quant size\s*=\s*([\d.]+)\s*MiB\s*\(([\d.]+)\s*BPW\)")
FALLBACK_RE = re.compile(r"(fallback|falling back|not supported|invalid type)", re.IGNORECASE)


def build_map(core_gu: str, core_dn: str, outer: str) -> str:
    lines: list[str] = []
    for blk in range(24):
        if blk in CORE:
            lines.append(f"blk.{blk}.ffn_gate_up_exps.weight={core_gu}")
            lines.append(f"blk.{blk}.ffn_down_exps.weight={core_dn}")
        else:
            lines.append(f"blk.{blk}.ffn_gate_up_exps.weight={outer}")
            lines.append(f"blk.{blk}.ffn_down_exps.weight={outer}")
    return "\n".join(lines) + "\n"


def dry_run(base: Path, map_path: Path, emb: str, out: str) -> dict:
    cmd = [
        str(ENGINE),
        "--allow-requantize",
        "--dry-run",
        "--tensor-type-file",
        str(map_path),
        "--token-embedding-type",
        emb,
        "--output-tensor-type",
        out,
        str(base),
        str(base.with_name("_jetsam_dryrun.gguf")),
        "Q4_K",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    text = (proc.stdout or "") + (proc.stderr or "")

    size_mib = bpw = None
    if m := SIZE_RE.search(text):
        size_mib = float(m.group(1))
        bpw = float(m.group(2))

    fallbacks = [ln.strip() for ln in text.splitlines() if FALLBACK_RE.search(ln)]
    return {
        "size_mib": size_mib,
        "bpw": bpw,
        "fallbacks": fallbacks[:12],
        "fallback_count": len(fallbacks),
    }


def budget(size_mib: float | None) -> dict:
    if size_mib is None:
        return {}
    file_gib = size_mib / 1024
    total = file_gib + MEASURED_OVERHEAD_GIB
    return {
        "file_gib": round(file_gib, 3),
        "projected_process_gib": round(total, 3),
        "headroom_vs_driver_gib": round(DRIVER_TOTAL_GIB - total, 3),
        "fits_with_safety": bool(total + SAFETY_GIB <= DRIVER_TOTAL_GIB),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    if not args.base.exists():
        print(f"[ERROR] base GGUF not found: {args.base}", file=sys.stderr)
        return 2

    repo = Path(__file__).resolve().parent.parent
    out_path = args.out or (repo / "reports" / "jetsam_ladder.json")
    maps_dir = repo / "reports" / "jetsam_maps"
    maps_dir.mkdir(parents=True, exist_ok=True)

    print(f"base: {args.base} ({args.base.stat().st_size / 1024**3:.3f} GiB)")
    print(f"driver total {DRIVER_TOTAL_GIB:.2f} GiB, measured overhead {MEASURED_OVERHEAD_GIB} GiB, "
          f"safety {SAFETY_GIB} GiB")
    print(f"=> file must be <= {DRIVER_TOTAL_GIB - MEASURED_OVERHEAD_GIB - SAFETY_GIB:.2f} GiB\n")

    results = []
    for name, (core_gu, core_dn, outer, emb, out) in LADDER.items():
        map_path = maps_dir / f"{name}.txt"
        map_path.write_text(build_map(core_gu, core_dn, outer), encoding="utf-8")
        print(f"[{name}] core {core_gu}/{core_dn}, outer {outer}, emb {emb}, out {out} ...", flush=True)
        res = dry_run(args.base, map_path, emb, out)
        if res["size_mib"] is None:
            print(f"  !! dry-run produced no size (fallbacks={res['fallback_count']})", flush=True)
        else:
            b = budget(res["size_mib"])
            print(
                f"  {res['size_mib']:.2f} MiB ({res['bpw']} BPW) = {b['file_gib']:.3f} GiB | "
                f"process ~{b['projected_process_gib']:.2f} GiB | "
                f"headroom {b['headroom_vs_driver_gib']:+.2f} GiB | "
                f"{'FITS' if b['fits_with_safety'] else 'OVER'} | fallbacks={res['fallback_count']}",
                flush=True,
            )
        results.append(
            {
                "name": name,
                "map": {"core_gate_up": core_gu, "core_down": core_dn, "outer": outer,
                        "embedding": emb, "output": out},
                **res,
                **budget(res["size_mib"]),
            }
        )

    report = {
        "base": str(args.base),
        "base_bytes": args.base.stat().st_size,
        "constraint": "ffn_down_exps is 1152-wide; 1152 % 256 != 0 so no 256-block K-quant applies",
        "driver_total_gib": round(DRIVER_TOTAL_GIB, 3),
        "measured_overhead_gib": MEASURED_OVERHEAD_GIB,
        "safety_gib": SAFETY_GIB,
        "ladder": results,
    }
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
