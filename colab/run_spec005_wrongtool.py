"""
SPEC005 G2 Wrong-Tool Diagnostic Runner (seed=6700, temp 0.0, one lever: system prompt)

Cells:
  C0-baseline : sealed system prompt, items G2-06 + G2-09, full transcript capture
  C1-steer    : tool-preference system prompt, same two items
  C1F-full20  : tool-preference system prompt, all 20 held-out items (run ONLY if C1
                flips both items, per the frozen spec)
  C2-fewshot  : v2 lever - preference prompt + two worked examples (de-contaminated:
                different files/content than the graded items), items G2-06 + G2-09
  C2F-full20  : v2 lever prompt, all 20 held-out items (run ONLY if C2 flips both)

Everything except the system prompt is byte-identical to the sealed SPEC-003 gate
runner (colab/run_spec003_gates.py): tools list, request body, grader logic, seed,
temperature, max_tokens, timeout.

Usage:
  uv run python run_spec005_wrongtool.py --cell C0
  uv run python run_spec005_wrongtool.py --cell C1
  uv run python run_spec005_wrongtool.py --cell C1F
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

SEED = 6700
BASELINE_SYSTEM = "You are a concise, accurate Windows systems and coding assistant."
STEER_SUFFIX = (
    " When a task can be accomplished with the dedicated file tools, prefer them over "
    "the powershell tool: use write_file to create or overwrite a file, edit_file to "
    "replace text inside a file, and read_file to inspect a file."
)
STEER_SYSTEM = BASELINE_SYSTEM + STEER_SUFFIX
FEWSHOT_SYSTEM = (
    BASELINE_SYSTEM
    + STEER_SUFFIX
    + " Examples of preferred tool use:"
    + " Task: create a file D:\\notes\\todo.txt containing 'buy 2x8GB RAM'."
    + " Preferred call: write_file with path D:\\notes\\todo.txt and content"
    + " 'buy 2x8GB RAM'."
    + " Task: in settings.json, replace '\"port\": 8080' with '\"port\": 9931'."
    + " Preferred call: edit_file with path settings.json, target '\"port\": 8080',"
    + " and replacement '\"port\": 9931'."
)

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


def post_chat(base_url: str, system: str, prompt: str, max_tokens: int, timeout_s: int) -> dict:
    body: dict = {
        "model": "local",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.0,
        "seed": SEED,
        "max_tokens": max_tokens,
        "tools": TOOLS_SPEC,
        "tool_choice": "auto",
    }
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    data["_wall_s"] = time.perf_counter() - t0
    return data


def grade_tool_item(item: dict, resp: dict) -> tuple:
    """Identical logic to the sealed runner's tool_call branch."""
    msg = resp["choices"][0]["message"]
    tool_calls = msg.get("tool_calls") or []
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
    return False, "no tool_call emitted"


def main() -> None:
    parser = argparse.ArgumentParser(description="SPEC005 wrong-tool cells")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--cell", required=True, choices=["C0", "C1", "C1F", "C2", "C2F"])
    parser.add_argument(
        "--prompts",
        type=Path,
        default=Path(__file__).resolve().parent / "data" / "heldout_pi_smoke_20_seed6700.jsonl",
    )
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()

    items = [json.loads(line) for line in args.prompts.read_text(encoding="utf-8").splitlines() if line.strip()]
    if args.cell in ("C0", "C1", "C2"):
        items = [i for i in items if i["id"] in ("G2-06", "G2-09")]
    system = (
        BASELINE_SYSTEM
        if args.cell == "C0"
        else (STEER_SYSTEM if args.cell in ("C1", "C1F") else FEWSHOT_SYSTEM)
    )

    results = []
    for item in items:
        resp = post_chat(args.base_url, system, item["prompt"], args.max_tokens, args.timeout)
        ok, reason = grade_tool_item(item, resp)
        msg = resp["choices"][0]["message"]
        timings = resp.get("timings", {})
        tps = timings.get("predicted_per_second")
        entry = {
            "id": item["id"],
            "category": item["category"],
            "expect_tool": item["expect_tool"],
            "system_prompt": system,
            "pass": ok,
            "reason": reason,
            "finish_reason": resp["choices"][0].get("finish_reason"),
            "tool_calls": [
                {
                    "name": tc.get("function", {}).get("name", ""),
                    "arguments": tc.get("function", {}).get("arguments", ""),
                }
                for tc in (msg.get("tool_calls") or [])
            ],
            "content": (msg.get("content") or "")[:2000],
            "tok_per_s": round(float(tps), 2) if tps else None,
            "wall_s": round(resp["_wall_s"], 2),
            "seed": SEED,
            "temperature": 0.0,
            "max_tokens": args.max_tokens,
        }
        results.append(entry)
        print(
            f"[{item['id']}] {'PASS' if ok else 'FAIL'} "
            f"({entry['finish_reason']}) | {reason} | tok/s={tps}"
        )

    passed = sum(1 for r in results if r["pass"])
    report = {
        "spec": "SPEC005-G2-WRONGTOOL",
        "cell": args.cell,
        "label": {"C0": "C0-baseline", "C1": "C1-steer", "C1F": "C1F-full20", "C2": "C2-fewshot", "C2F": "C2F-full20"}[args.cell],
        "run_config": {
            "base_url": args.base_url,
            "max_tokens": args.max_tokens,
            "request_timeout_s": args.timeout,
            "seed": SEED,
            "temperature": 0.0,
        },
        "summary": {
            "passed": passed,
            "total": len(results),
            "pct": round(100.0 * passed / len(results), 1) if results else 0.0,
        },
        "items": results,
    }

    out_path = Path(__file__).resolve().parent.parent / "reports" / f"spec005_{{}}.json".format(
        {"C0": "G2wrongtool_C0-baseline", "C1": "G2wrongtool_C1-steer", "C1F": "G2wrongtool_C1F-full20", "C2": "G2wrongtool_C2-fewshot", "C2F": "G2wrongtool_C2F-full20"}[args.cell]
    )
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== SPEC005 SUMMARY ===")
    print(json.dumps(report["summary"], indent=2))
    print(f"Saved report -> {out_path}")


if __name__ == "__main__":
    main()
