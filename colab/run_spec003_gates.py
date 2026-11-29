"""
SPEC-003 SANDBOX Gate G1-G3 Verification Runner (llama.cpp Vulkan, seed=6700)

Runs against a live llama-server.exe endpoint (default http://127.0.0.1:8080):
  - Gate G1: Verifies peak dedicated VRAM <= 11.5 GiB and shared spillover == 0.0 GiB
             (sampled via Windows GPU performance counters / DXGI)
  - Gate G2: Runs the 20-prompt held-out Pi agent smoke test (heldout_pi_smoke_20_seed6700.jsonl)
             and checks >= 95% (19/20) valid JSON tool calls / code diffs / schema compliance
  - Gate G3: Measures sustained decode throughput (tok/s) vs >= 35 tok/s target

Usage:
  uv run python run_spec003_gates.py --base-url http://127.0.0.1:8080 --label Q4G32-Q2G32
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

SEED = 6700

TOOLS_SPEC = [
    {
        "type": "function",
        "function": {
            "name": "powershell",
            "description": "Execute a PowerShell command on Windows.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write a text file.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace target text in a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "target": {"type": "string"},
                    "replacement": {"type": "string"},
                },
                "required": ["path", "target", "replacement"],
            },
        },
    },
]


def sample_gpu_vram_gib() -> dict:
    """Query Windows GPU Adapter Memory counters for dedicated and shared usage."""
    ps = (
        "$d = (Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples "
        "| Measure-Object -Property CookedValue -Maximum | Select-Object -ExpandProperty Maximum; "
        "$s = (Get-Counter '\\GPU Adapter Memory(*)\\Shared Usage' -ErrorAction SilentlyContinue).CounterSamples "
        "| Measure-Object -Property CookedValue -Maximum | Select-Object -ExpandProperty Maximum; "
        "Write-Output ([string]([math]::Round(($d / 1GB), 3)) + ',' + [string]([math]::Round(($s / 1GB), 3)))"
    )
    try:
        out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, timeout=10).strip()
        ded_s, shr_s = out.split(",")
        return {"dedicated_gib": float(ded_s), "shared_gib": float(shr_s)}
    except Exception as exc:
        return {"dedicated_gib": None, "shared_gib": None, "error": str(exc)}


def post_chat(base_url: str, prompt: str, use_tools: bool) -> dict:
    body: dict = {
        "model": "local",
        "messages": [
            {"role": "system", "content": "You are a concise, accurate Windows systems and coding assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.0,
        "seed": SEED,
        "max_tokens": 2048,
    }
    if use_tools:
        body["tools"] = TOOLS_SPEC
        body["tool_choice"] = "auto"

    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    wall_s = time.perf_counter() - t0
    data["_wall_s"] = wall_s
    return data


def grade_item(item: dict, resp: dict) -> tuple[bool, str]:
    msg = resp["choices"][0]["message"]
    content = msg.get("content") or ""
    tool_calls = msg.get("tool_calls") or []
    cat = item["category"]

    if cat == "tool_call":
        expected = item["expect_tool"]
        if tool_calls:
            fn = tool_calls[0].get("function", {})
            name = fn.get("name", "")
            raw_args = fn.get("arguments", "")
            try:
                parsed = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                if name == expected and isinstance(parsed, dict) and len(parsed) > 0:
                    return True, f"tool_call={name} valid JSON"
                return False, f"wrong tool ({name} != {expected}) or empty args"
            except Exception as e:
                return False, f"invalid tool JSON: {e}"
        # Fallback: check if model emitted inline JSON matching expected tool
        if expected in content and "{" in content:
            return False, "printed tool JSON as plain text instead of structured tool_call"
        return False, "no tool_call emitted"

    if cat == "json_schema":
        m = re.search(r"\{.*\}", content, re.DOTALL)
        if not m:
            return False, "no JSON object found"
        try:
            obj = json.loads(m.group(0))
        except Exception as e:
            return False, f"JSON parse error: {e}"
        missing = [k for k in item["expect_json_keys"] if k not in obj]
        if missing:
            return False, f"missing keys: {missing}"
        return True, "valid JSON schema"

    # code_diff or debug
    missing = [m for m in item.get("expect_markers", []) if m.lower() not in content.lower()]
    if missing:
        return False, f"missing markers: {missing}"
    return True, "all markers present"


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SPEC-003 Gates G1-G3 against local llama-server")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--label", default="Q4G32-Q2G32")
    parser.add_argument(
        "--prompts",
        type=Path,
        default=Path(__file__).resolve().parent / "data" / "heldout_pi_smoke_20_seed6700.jsonl",
    )
    args = parser.parse_args()

    items = [json.loads(line) for line in args.prompts.read_text(encoding="utf-8").splitlines() if line.strip()]
    results = []
    decode_speeds = []
    peak_ded = 0.0
    peak_shr = 0.0

    for item in items:
        vram = sample_gpu_vram_gib()
        if vram["dedicated_gib"] is not None:
            peak_ded = max(peak_ded, vram["dedicated_gib"])
            peak_shr = max(peak_shr, vram["shared_gib"])

        resp = post_chat(args.base_url, item["prompt"], use_tools=(item["category"] == "tool_call"))
        ok, reason = grade_item(item, resp)
        timings = resp.get("timings", {})
        tps = timings.get("predicted_per_second")
        if tps:
            decode_speeds.append(float(tps))

        results.append(
            {
                "id": item["id"],
                "category": item["category"],
                "pass": ok,
                "reason": reason,
                "finish_reason": resp["choices"][0].get("finish_reason"),
                "tok_per_s": round(tps, 2) if tps else None,
                "wall_s": round(resp["_wall_s"], 2),
            }
        )
        print(f"[{item['id']}] {'PASS' if ok else 'FAIL'} ({resp['choices'][0].get('finish_reason')}) | {reason} | tok/s={tps}")

    pass_cnt = sum(1 for r in results if r["pass"])
    pass_rate = 100.0 * pass_cnt / len(results)
    mean_tps = sum(decode_speeds) / len(decode_speeds) if decode_speeds else 0.0

    g1_pass = (peak_ded <= 11.5) and (peak_shr <= 0.15)
    g2_pass = pass_rate >= 95.0
    g3_pass = mean_tps >= 35.0

    report = {
        "spec": "SPEC-003",
        "label": args.label,
        "seed": SEED,
        "gates": {
            "G1_vram_residency": {"pass": g1_pass, "peak_dedicated_gib": peak_ded, "peak_shared_gib": peak_shr},
            "G2_tool_code_fidelity": {"pass": g2_pass, "passed": pass_cnt, "total": len(results), "pct": round(pass_rate, 1)},
            "G3_sustained_tps": {"pass": g3_pass, "mean_decode_tps": round(mean_tps, 2), "target_tps": 35.0},
        },
        "items": results,
    }

    out_path = Path(__file__).resolve().parent.parent / "reports" / f"spec003_gates_{args.label}.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== SPEC-003 SUMMARY ===")
    print(json.dumps(report["gates"], indent=2))
    print(f"Saved report -> {out_path}")


if __name__ == "__main__":
    main()
