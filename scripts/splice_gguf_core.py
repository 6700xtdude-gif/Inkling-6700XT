"""
Zero-CU lossless GGUF v3 binary tensor splicer (CPU + disk only, zero GPU).

Copies the KV metadata section verbatim from `--base`, then streams each tensor's
raw bytes directly from `--base` or `--donor` (matched by `--replace-regex`),
optionally dropping obsolete tensors (e.g., NVFP4 `.scale` tensors when replacing
NVFP4 weights with Q4_0) via `--drop-regex`.

Every tensor offset is recomputed on the base file's `general.alignment` (default 32),
and the output file is verified immediately by re-parsing its GGUF header and computing
its SHA-256 hash.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect_inkling_tensors import GGUF_MAGIC, parse_gguf_layout, read_scalar_or_str, read_str


def locate_kv_end(path: Path) -> tuple[int, int, int]:
    """Return (version, kv_count, kv_end_offset) for a GGUF file."""
    with open(path, "rb") as f:
        magic = struct.unpack("<I", f.read(4))[0]
        if magic != GGUF_MAGIC:
            raise ValueError(f"Not a GGUF file: {path}")
        version = struct.unpack("<I", f.read(4))[0]
        _tensor_count = struct.unpack("<Q", f.read(8))[0]
        kv_count = struct.unpack("<Q", f.read(8))[0]
        for _ in range(kv_count):
            _key = read_str(f)
            vtype = struct.unpack("<I", f.read(4))[0]
            _val = read_scalar_or_str(f, vtype)
        kv_end = f.tell()
    return version, kv_count, kv_end


def align_up(n: int, alignment: int) -> int:
    return ((n + alignment - 1) // alignment) * alignment


def pack_str(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<Q", len(b)) + b


def splice_gguf(
    base_path: Path,
    donor_path: Path,
    out_path: Path,
    replace_regex: str,
    drop_regex: str | None = None,
    dry_run: bool = False,
) -> dict:
    t0 = time.perf_counter()
    b_ver, b_meta, b_tensors, b_data_start = parse_gguf_layout(base_path)
    d_ver, _d_meta, d_tensors, d_data_start = parse_gguf_layout(donor_path)
    if b_ver != d_ver:
        raise ValueError(f"GGUF version mismatch: base v{b_ver} vs donor v{d_ver}")

    ver, kv_count, kv_end = locate_kv_end(base_path)
    alignment = int(b_meta.get("general.alignment", 32) or 32)
    donor_map = {t["name"]: t for t in d_tensors}

    rep_rx = re.compile(replace_regex)
    drop_rx = re.compile(drop_regex) if drop_regex else None

    plan = []
    replaced_cnt = 0
    dropped_cnt = 0
    cur_off = 0

    for bt in b_tensors:
        name = bt["name"]
        if drop_rx and drop_rx.search(name):
            dropped_cnt += 1
            continue
        if rep_rx.search(name):
            if name not in donor_map:
                raise KeyError(f"Replace target '{name}' not found in donor {donor_path}")
            dt = donor_map[name]
            if bt["dims"] != dt["dims"]:
                raise ValueError(f"Shape mismatch on {name}: base {bt['dims']} vs donor {dt['dims']}")
            src_kind = "donor"
            src_tensor = dt
            src_data_start = d_data_start
            replaced_cnt += 1
        else:
            src_kind = "base"
            src_tensor = bt
            src_data_start = b_data_start

        nbytes = src_tensor["bytes"]
        plan.append(
            {
                "name": name,
                "dims": src_tensor["dims"],
                "ggml_type": src_tensor["ggml_type"],
                "type_name": src_tensor["type_name"],
                "bytes": nbytes,
                "out_offset": cur_off,
                "src_kind": src_kind,
                "src_abs_offset": src_data_start + src_tensor["offset"],
            }
        )
        cur_off = align_up(cur_off + nbytes, alignment)

    print(
        f"[splice] base={base_path.name} ({len(b_tensors)} tensors) + donor={donor_path.name}\n"
        f"         kept={len(plan)} | replaced={replaced_cnt} | dropped={dropped_cnt} | align={alignment} B\n"
        f"         payload={cur_off / 1024**3:.3f} GiB -> {out_path}"
    )
    if dry_run:
        return {"dry_run": True, "kept": len(plan), "replaced": replaced_cnt, "dropped": dropped_cnt}

    # Read verbatim KV bytes from base (offset 24..kv_end)
    with open(base_path, "rb") as fb:
        fb.seek(24)
        kv_bytes = fb.read(kv_end - 24)

    # Build new GGUF header + tensor table
    hdr = bytearray()
    hdr += struct.pack("<IIQQ", GGUF_MAGIC, ver, len(plan), kv_count)
    hdr += kv_bytes
    for entry in plan:
        hdr += pack_str(entry["name"])
        hdr += struct.pack("<I", len(entry["dims"]))
        for d in entry["dims"]:
            hdr += struct.pack("<Q", d)
        hdr += struct.pack("<IQ", entry["ggml_type"], entry["out_offset"])

    padded_hdr_len = align_up(len(hdr), alignment)
    hdr += b"\x00" * (padded_hdr_len - len(hdr))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    hasher = hashlib.sha256()
    chunk_sz = 16 * 1024 * 1024

    with open(base_path, "rb") as fb, open(donor_path, "rb") as fd, open(tmp_path, "wb") as fout:
        fout.write(hdr)
        hasher.update(hdr)
        written_payload = 0

        for entry in plan:
            pad_needed = entry["out_offset"] - written_payload
            if pad_needed > 0:
                z = b"\x00" * pad_needed
                fout.write(z)
                hasher.update(z)
                written_payload += pad_needed

            src_f = fd if entry["src_kind"] == "donor" else fb
            src_f.seek(entry["src_abs_offset"])
            rem = entry["bytes"]
            while rem > 0:
                buf = src_f.read(min(chunk_sz, rem))
                if not buf:
                    raise EOFError(f"Unexpected EOF copying {entry['name']} from {entry['src_kind']}")
                fout.write(buf)
                hasher.update(buf)
                rem -= len(buf)
                written_payload += len(buf)

    if out_path.exists():
        out_path.unlink()
    tmp_path.rename(out_path)

    # Immediate read-back header verification
    v2, _m2, t2, _ds2 = parse_gguf_layout(out_path)
    assert v2 == ver and len(t2) == len(plan), f"Header verify failed: {len(t2)} != {len(plan)}"
    dt = time.perf_counter() - t0
    sha = hasher.hexdigest()
    sz = out_path.stat().st_size
    print(f"[OK] Wrote {out_path.name} ({sz / 1024**3:.3f} GiB, {sz:,} B) in {dt:.1f}s | SHA-256: {sha}")
    return {
        "out_path": str(out_path),
        "size_bytes": sz,
        "size_gib": round(sz / 1024**3, 3),
        "sha256": sha,
        "tensors": len(plan),
        "replaced": replaced_cnt,
        "dropped": dropped_cnt,
        "elapsed_s": round(dt, 1),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Zero-CU lossless GGUF v3 binary tensor splicer")
    ap.add_argument("--base", type=Path, required=True)
    ap.add_argument("--donor", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--replace-regex", required=True, help="Regex of tensor names to copy from --donor")
    ap.add_argument("--drop-regex", default=None, help="Optional regex of base tensor names to omit")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    splice_gguf(args.base, args.donor, args.out, args.replace_regex, args.drop_regex, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
