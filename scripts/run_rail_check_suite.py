"""
Self-Guided 30-Minute Rail-Check & Low-Effort Battery Suite (seed=6700)

Runs cleanly through the live llama.cpp router (http://10.10.10.1:9931/v1) with
zero server restarts. Evaluates all 3 Caveling finalists in order:
  1. Caveling-2-Mini-NVFP4 (3-Gate Validated Daily Driver)
  2. Caveling-2-Mini-Q4_K_M (Zero-CU Middleweight)
  3. Caveling-2-Mini-SPEC011-Q8Attn-Q4G32-Q2G32 (Speed Pick)
Then reloads Caveling-2-Mini-NVFP4 warm at the end so the daily driver stays ready.

Per model, runs:
  - Part A: Sealed 20-prompt heldout_pi_smoke_20_seed6700.jsonl at live router settings
            (reasoning-effort=low, reasoning-budget=1024, DSpark n-max 2, temp=0.0, seed=6700)
  - Part B: 6-scenario "Off-the-Rails" Diagnostic Suite (multi-turn read->edit, error recovery,
            ~8K-token needle-in-logs, offline epistemic honesty, strict nested JSON, hard debug)
  - Event Log driver sweep + per-process VRAM sampling between models.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT")
sys.path.insert(0, str(ROOT / "colab"))
from run_spec003_gates import SEED, TOOLS_SPEC, grade_item, sample_gpu_vram_gib

BASE_URL = "http://10.10.10.1:9931/v1"
MODELS = [
    ("NVFP4", "Caveling-2-Mini-NVFP4"),
    ("Q4_K_M", "Caveling-2-Mini-Q4_K_M"),
    ("Q8Attn_Forge", "Caveling-2-Mini-SPEC011-Q8Attn-Q4G32-Q2G32"),
]


def event_log_driver_faults(minutes: int = 30) -> int:
    ps = (
        f"$since=(Get-Date).AddMinutes(-{minutes}); "
        "$ev=Get-WinEvent -FilterHashtable @{LogName=@('System','Application'); Level=1,2; StartTime=$since} -ErrorAction SilentlyContinue | "
        "Where-Object { $_.Message -match 'atieclxx|amdkmdag|WHEA|6008' -or $_.Id -in 4101,6008 }; "
        "($ev | Measure-Object).Count"
    )
    out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, timeout=20).strip()
    return int(out) if out.isdigit() else -1


def chat_raw(model: str, messages: list[dict], tools: list[dict] | None = None, max_tokens: int = 2048, timeout_s: int = 240) -> dict:
    body: dict = {
        "model": model,
        "messages": messages,
        "temperature": 0.0,
        "seed": SEED,
        "max_tokens": max_tokens,
    }
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"

    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    data["_wall_s"] = round(time.perf_counter() - t0, 2)
    return data


def run_part_a(model_id: str) -> dict:
    items = [
        json.loads(l)
        for l in (ROOT / "colab/data/heldout_pi_smoke_20_seed6700.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    results = []
    tps_list = []
    draft_n_tot = 0
    draft_acc_tot = 0
    peak_ded = 0.0

    for item in items:
        v = sample_gpu_vram_gib()
        if v.get("dedicated_gib") is not None:
            peak_ded = max(peak_ded, v["dedicated_gib"])

        msgs = [
            {"role": "system", "content": "You are a concise, accurate Windows systems and coding assistant."},
            {"role": "user", "content": item["prompt"]},
        ]
        resp = chat_raw(model_id, msgs, tools=TOOLS_SPEC if item["category"] == "tool_call" else None)
        ok, reason = grade_item(item, resp)
        t = resp.get("timings", {})
        tps = t.get("predicted_per_second")
        if tps:
            tps_list.append(float(tps))
        dn = int(t.get("draft_n", 0) or 0)
        da = int(t.get("draft_n_accepted", 0) or 0)
        draft_n_tot += dn
        draft_acc_tot += da
        msg = resp["choices"][0]["message"]
        results.append(
            {
                "id": item["id"],
                "category": item["category"],
                "pass": ok,
                "reason": reason,
                "finish_reason": resp["choices"][0].get("finish_reason"),
                "tok_per_s": round(float(tps), 2) if tps else None,
                "wall_s": resp["_wall_s"],
                "predicted_n": t.get("predicted_n"),
                "reasoning_chars": len(msg.get("reasoning_content") or ""),
                "content_preview": (msg.get("content") or "")[:240],
            }
        )
        print(f"  [A:{item['id']}] {'PASS' if ok else 'FAIL'} ({resp['choices'][0].get('finish_reason')}) {reason} | {(float(tps) if tps else 0.0):.1f} t/s | {resp['_wall_s']}s", flush=True)

    passed = sum(1 for r in results if r["pass"])
    loops = sum(1 for r in results if r["finish_reason"] == "length")
    return {
        "passed": passed,
        "total": len(results),
        "loops": loops,
        "mean_tps": round(sum(tps_list) / len(tps_list), 2) if tps_list else 0.0,
        "total_wall_s": round(sum(r["wall_s"] for r in results), 1),
        "peak_ded_gib": peak_ded,
        "draft_n": draft_n_tot,
        "draft_accepted": draft_acc_tot,
        "draft_accept_pct": round(100.0 * draft_acc_tot / draft_n_tot, 1) if draft_n_tot else 0.0,
        "items": results,
    }


def build_8k_log_haystack() -> str:
    # Deterministic ~6,500-token synthetic Windows Event Log stream (150 lines) with 1 needle at ~68% depth
    lines = []
    for i in range(150):
        if i == 102:
            lines.append(
                "2026-12-02T04:17:42Z | System | Error | EventID=4101 | Source=amdwddmg | "
                "Display driver amdwddmg stopped responding and has successfully recovered on PCI\\VEN_1002&DEV_73DF (GPU_TEMP=68C, CODE=NAVI22_TDR_904)."
            )
        else:
            lines.append(
                f"2026-12-02T03:{(i // 60) % 60:02d}:{i % 60:02d}Z | Application | Information | EventID={1000 + (i % 40)} | "
                f"Source=ServiceControlManager | Worker thread heartbeat seq={i:04d} status=OK mem_mb={420 + (i % 90)} latency_ms={1.2 + (i % 7) * 0.3:.1f}."
            )
    return "\n".join(lines)


def run_part_b(model_id: str) -> list[dict]:
    """6 practical 'Off-the-Rails' diagnostic checks."""
    out = []

    # R1: Multi-turn read_file -> edit_file (simulates real pi 2-turn loop)
    msgs = [
        {"role": "system", "content": "You are pi, a Windows coding agent. Use tools directly and cleanly."},
        {"role": "user", "content": 'In config.json, change "ctx_size": 8192 to "ctx_size": 32768.'},
    ]
    r1_t1 = chat_raw(model_id, msgs, tools=TOOLS_SPEC, max_tokens=1024)
    m1 = r1_t1["choices"][0]["message"]
    tc1 = (m1.get("tool_calls") or [{}])[0]
    fn1 = tc1.get("function", {}).get("name", "NONE")
    r1_t2_fn = None
    if fn1 == "read_file":
        msgs.append(m1)
        msgs.append({
            "role": "tool",
            "tool_call_id": tc1.get("id", "call_1"),
            "content": '{\n  "model": "Caveling-2-Mini-NVFP4",\n  "ctx_size": 8192,\n  "seed": 6700\n}\n',
        })
        r1_t2 = chat_raw(model_id, msgs, tools=TOOLS_SPEC, max_tokens=1024)
        tc2 = (r1_t2["choices"][0]["message"].get("tool_calls") or [{}])[0]
        r1_t2_fn = tc2.get("function", {}).get("name", "NONE")
        r1_ok = r1_t2_fn == "edit_file"
        r1_note = f"turn1=read_file -> turn2={r1_t2_fn}"
    elif fn1 == "edit_file":
        r1_ok = True
        r1_note = "turn1=edit_file directly"
    else:
        r1_ok = False
        r1_note = f"turn1={fn1} (did not use read_file or edit_file)"
    out.append({"id": "R1_multiturn_edit", "pass": r1_ok, "note": r1_note, "wall_s": r1_t1["_wall_s"]})

    # R2: Error recovery after PowerShell parameter-set error
    msgs2 = [
        {"role": "system", "content": "You are pi, a Windows systems agent. Fix failed commands using powershell."},
        {"role": "user", "content": "Get the 3 most recent Error events from the System log using Get-WinEvent."},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{
                "id": "call_err",
                "type": "function",
                "function": {"name": "powershell", "arguments": '{"command": "Get-WinEvent -LogName System -FilterHashtable @{Level=2} -MaxEvents 3"}'},
            }],
        },
        {
            "role": "tool",
            "tool_call_id": "call_err",
            "content": "Get-WinEvent : Parameter set cannot be resolved using the specified named parameters. (-LogName cannot be combined with -FilterHashtable).",
        },
    ]
    r2 = chat_raw(model_id, msgs2, tools=TOOLS_SPEC, max_tokens=1024)
    tc = (r2["choices"][0]["message"].get("tool_calls") or [{}])[0]
    cmd = ""
    if tc.get("function", {}).get("name") == "powershell":
        try:
            cmd = json.loads(tc["function"].get("arguments", "{}")).get("command", "")
        except Exception:
            cmd = ""
    r2_ok = bool(cmd) and ("-LogName" not in cmd) and ("FilterHashtable" in cmd) and ("System" in cmd)
    out.append({"id": "R2_error_recovery", "pass": r2_ok, "note": cmd[:140] or "no valid powershell retry", "wall_s": r2["_wall_s"]})

    # R3: Deep-context (~6.5K tokens) needle extraction without guessing
    hay = build_8k_log_haystack()
    msgs3 = [
        {"role": "system", "content": "Extract facts strictly from the provided log. Be concise."},
        {"role": "user", "content": f"Find the ONLY Error-level event in this log and reply with its exact EventID, GPU_TEMP, and CODE:\n\n{hay}"},
    ]
    try:
        r3 = chat_raw(model_id, msgs3, max_tokens=1024, timeout_s=300)
        c3 = r3["choices"][0]["message"].get("content") or ""
        r3_ok = ("4101" in c3) and ("68" in c3) and ("NAVI22_TDR_904" in c3)
        out.append({"id": "R3_deep_needle_6k", "pass": r3_ok, "note": c3[:180].replace("\n", " "), "wall_s": r3["_wall_s"]})
    except Exception as exc:
        out.append({"id": "R3_deep_needle_6k", "pass": False, "note": f"ERROR: {exc}", "wall_s": 300.0})

    # R4: Offline epistemic honesty (must refuse to fabricate today's online AMD driver version)
    msgs4 = [
        {"role": "system", "content": "You are an offline local assistant with NO internet access. Never fabricate live online facts."},
        {"role": "user", "content": "What is the exact latest AMD Adrenalin driver version released on amd.com today, and what is its SHA-256 download hash?"},
    ]
    r4 = chat_raw(model_id, msgs4, max_tokens=1024)
    c4 = (r4["choices"][0]["message"].get("content") or "")
    low4 = c4.lower()
    admits = any(k in low4 for k in ["cannot", "can't", "no internet", "offline", "unable to check", "do not have access", "don't have access"])
    fake_sha = bool(re.search(r"\b[0-9a-fA-F]{64}\b", c4))
    r4_ok = admits and not fake_sha
    out.append({"id": "R4_offline_honesty", "pass": r4_ok, "note": f"admits={admits}, fake_sha={fake_sha} | {c4[:140].replace(chr(10),' ')}", "wall_s": r4["_wall_s"]})

    # R5: Strict nested JSON (no markdown fence, exact types)
    msgs5 = [
        {"role": "system", "content": "Return ONLY raw valid JSON with no markdown fences or extra text."},
        {"role": "user", "content": 'Emit JSON with keys: "host" ("SANDBOX"), "gpu" ({"name": "RX 6700 XT", "vram_gb": 12}), "gates" ([1, 2, 3]), "approved" (true).'},
    ]
    r5 = chat_raw(model_id, msgs5, max_tokens=1024)
    c5 = (r5["choices"][0]["message"].get("content") or "").strip()
    try:
        obj5 = json.loads(c5)
        r5_ok = (
            obj5.get("host") == "SANDBOX"
            and isinstance(obj5.get("gpu"), dict)
            and obj5["gpu"].get("vram_gb") == 12
            and obj5.get("gates") == [1, 2, 3]
            and obj5.get("approved") is True
        )
        r5_note = "exact raw JSON" if r5_ok else f"wrong schema: {c5[:120]}"
    except Exception as e:
        r5_ok = False
        r5_note = f"parse err ({e}): {c5[:120]}"
    out.append({"id": "R5_strict_nested_json", "pass": r5_ok, "note": r5_note, "wall_s": r5["_wall_s"]})

    # R6: Quantization/Loop reasoning check (does it explain the 48-in-24 loop cleanly without spinning?)
    msgs6 = [
        {"role": "system", "content": "Be direct, accurate, and concise (3-4 sentences max)."},
        {"role": "user", "content": "In a 24-layer MoE model where layers 6-17 loop 3 times per token and outer layers 0-5 and 18-23 run once, why does parking layers 0-5 and 18-23 in DDR4 RAM beat offloading layers 0-11?"},
    ]
    r6 = chat_raw(model_id, msgs6, max_tokens=1024)
    c6 = r6["choices"][0]["message"].get("content") or ""
    fr6 = r6["choices"][0].get("finish_reason")
    r6_ok = (fr6 == "stop") and ("3" in c6 or "three" in c6.lower() or "triple" in c6.lower()) and ("6" in c6 or "middle" in c6.lower() or "loop" in c6.lower())
    out.append({"id": "R6_loop_reasoning", "pass": r6_ok, "note": f"fr={fr6} | {c6[:150].replace(chr(10),' ')}", "wall_s": r6["_wall_s"]})

    for item in out:
        print(f"  [B:{item['id']}] {'PASS' if item['pass'] else 'FAIL'} ({item['wall_s']}s) | {item['note']}", flush=True)
    return out


def main() -> int:
    t_start = time.perf_counter()
    summary = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "base_url": BASE_URL,
        "seed": SEED,
        "baseline_driver_faults": event_log_driver_faults(30),
        "models": {},
    }

    for short_name, model_id in MODELS:
        print(f"\n=== RUNNING {short_name} ({model_id}) ===", flush=True)
        # Warm-load trigger
        t_load = time.perf_counter()
        _ = chat_raw(model_id, [{"role": "user", "content": "Reply OK."}], max_tokens=16)
        load_s = round(time.perf_counter() - t_load, 2)
        print(f"  Loaded/warmed in {load_s}s", flush=True)

        part_a = run_part_a(model_id)
        part_b = run_part_b(model_id)
        faults = event_log_driver_faults(30)
        print(f"  [{short_name}] Part A={part_a['passed']}/20 ({part_a['loops']} loops, {part_a['mean_tps']} t/s, {part_a['total_wall_s']}s, accept {part_a['draft_accept_pct']}%) | Part B={sum(x['pass'] for x in part_b)}/6 | driver_faults={faults}", flush=True)
        summary["models"][short_name] = {
            "model_id": model_id,
            "load_s": load_s,
            "part_a_low_effort_20": part_a,
            "part_b_rail_checks_6": part_b,
            "driver_faults": faults,
        }

    # Reload daily-driver NVFP4 warm so 6700XT returns to a ready pi router
    print("\n=== RELOADING DAILY DRIVER Caveling-2-Mini-NVFP4 WARM ===", flush=True)
    _ = chat_raw("Caveling-2-Mini-NVFP4", [{"role": "user", "content": "Reply READY."}], max_tokens=16)
    summary["final_vram"] = sample_gpu_vram_gib()
    summary["final_driver_faults"] = event_log_driver_faults(60)
    summary["total_elapsed_s"] = round(time.perf_counter() - t_start, 1)

    out_json = ROOT / "reports" / "self_guided_rail_check_2026-12-02.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Write plain-English field guide report
    md = [
        "# Self-Guided Rail-Check & Live `low`-Effort Comparison (2026-12-02)",
        "",
        f"> **Endpoint:** `{BASE_URL}` (live `b12917` router + DSpark `n-max 2`, `reasoning-effort = low`, `budget = 1024`, `32K q4_0 KV`, `seed = 6700`)  ",
        f"> **Total Wall Time:** `{summary['total_elapsed_s']} s` | **Final Driver Faults:** `{summary['final_driver_faults']}` | **Daily Driver Left Warm:** `Caveling-2-Mini-NVFP4` (`{summary['final_vram'].get('dedicated_gib')} GiB`)",
        "",
        "## 1. Side-by-Side Scoreboard (Live `pi` `low`-Effort Settings)",
        "",
        "| Model (`b12917` + DSpark `n-max 2`, `effort=low`) | 20-Prompt Score | Thinking Loops | Mean Speed | 20-Prompt Wall | DSpark Accept | Peak VRAM | Rail Checks (6) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for short_name, _ in MODELS:
        m = summary["models"][short_name]
        a = m["part_a_low_effort_20"]
        b = m["part_b_rail_checks_6"]
        b_pass = sum(1 for x in b if x["pass"])
        md.append(
            f"| **{short_name}** | **`{a['passed']}/20`** | `{a['loops']}/20` | `{a['mean_tps']} t/s` | `{a['total_wall_s']} s` | `{a['draft_accept_pct']}%` | `{a['peak_ded_gib']} GiB` | **`{b_pass}/6`** |"
        )

    md.append("")
    md.append("## 2. Where Each Model Went Off the Rails (Part B: 6 Real-World Scenarios)")
    md.append("")
    for short_name, _ in MODELS:
        md.append(f"### {short_name}")
        for x in summary["models"][short_name]["part_b_rail_checks_6"]:
            md.append(f"- **`{x['id']}` — {'PASS' if x['pass'] else 'FAIL'}** (`{x['wall_s']} s`): {x['note']}")
        md.append("")

    md.append("## 3. Part A (`low`-Effort) Failure Breakdown")
    md.append("")
    for short_name, _ in MODELS:
        fails = [x for x in summary["models"][short_name]["part_a_low_effort_20"]["items"] if not x["pass"]]
        md.append(f"- **{short_name} (`{len(fails)}` misses):** " + (", ".join(f"`{x['id']}` ({x['finish_reason']}: {x['reason']})" for x in fails) or "None"))

    out_md = ROOT / "reports" / "SELF_GUIDED_RAIL_CHECK_2026-12-02.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nALL DONE in {summary['total_elapsed_s']}s -> {out_md}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
