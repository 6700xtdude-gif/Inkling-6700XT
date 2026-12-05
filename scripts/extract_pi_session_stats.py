#!/usr/bin/env python3
"""extract_pi_session_stats.py — SPEC016 receipts extractor.

Reads one or more pi session .jsonl files and prints per-turn usage/speed,
quartile decode stats, big-prefill turns, and abort events. No hand-typed
numbers; everything comes from the raw JSONL (observed).

Usage:
    uv run --no-project python scripts/extract_pi_session_stats.py SESSION.jsonl [SESSION2.jsonl ...]
"""

import json
import os
import statistics
import sys

DECODE_ASSUME_TPS = 14.0  # rough decode rate used only to split prefill vs decode time
BIG_PREFILL_TOK = 2000


def textof(content):
    if isinstance(content, list):
        return "\n".join(x.get("text", "") for x in content
                         if isinstance(x, dict) and x.get("type") == "text")
    return str(content)


def toolsof(content):
    out = []
    if isinstance(content, list):
        for x in content:
            if isinstance(x, dict) and x.get("type") == "toolCall":
                args = x.get("arguments", {})
                brief = args.get("command") or args.get("path") or json.dumps(args)[:80]
                out.append((x.get("name"), str(brief)[:120].replace("\n", " ")))
    return out


def analyze(path):
    msgs = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                continue
            if o.get("type") == "message":
                msgs.append(o)

    print("=" * 100)
    print(f"SESSION: {os.path.basename(path)}")

    print("\n-- USER PROMPTS --")
    for o in msgs:
        m = o.get("message", {})
        if m.get("role") == "user":
            txt = textof(m.get("content")).strip()
            if txt and not txt.startswith("<"):
                print(f"  [{o['timestamp']}] {txt[:200]}")

    rows = []
    aborts = []
    for o in msgs:
        m = o.get("message", {})
        if m.get("role") != "assistant":
            continue
        u = m.get("usage", {})
        inp, cache, out = u.get("input", 0), u.get("cacheRead", 0), u.get("output", 0)
        dur = m.get("durationMs") or 0
        dur_s = dur / 1000.0
        tps = (out / dur_s) if dur_s and out else None
        if m.get("stopReason") == "aborted":
            aborts.append((o["timestamp"], dur_s, inp, out))
        rows.append({
            "ts": o["timestamp"], "input": inp, "cache": cache,
            "ctx": inp + cache, "out": out, "dur_s": dur_s,
            "tps": tps, "stop": m.get("stopReason"), "tools": toolsof(m.get("content")),
        })

    print("\n-- ASSISTANT TURNS --")
    hdr = f"{'timestamp':<26}{'ctx':>8}{'in':>7}{'out':>6}{'dur(s)':>8}{'tok/s':>8}  stop"
    print(hdr)
    for r in rows:
        tpss = f"{r['tps']:8.2f}" if r["tps"] else "       -"
        tname = r["tools"][0][0] if r["tools"] else ""
        print(f"{r['ts']:<26}{r['ctx']:>8}{r['input']:>7}{r['out']:>6}"
              f"{r['dur_s']:>8.1f}{tpss}  {str(r['stop']):<10} {tname}"
              + (f": {r['tools'][0][1][:80]}" if r["tools"] else ""))

    print("\n-- DECODE STATS (all turns with output) --")
    tps_list = [r["tps"] for r in rows if r["tps"]]
    ctxs = [r["ctx"] for r in rows if r["tps"]]
    if tps_list:
        print(f"  turns={len(tps_list)}  ctx {min(ctxs)}..{max(ctxs)}  "
              f"min={min(tps_list):.2f}  median={statistics.median(tps_list):.2f}  "
              f"mean={statistics.mean(tps_list):.2f}  max={max(tps_list):.2f}")
        pairs = sorted(zip(ctxs, tps_list))
        q = max(1, len(pairs) // 4)
        for i, name in enumerate(["Q1", "Q2", "Q3", "Q4"]):
            seg = pairs[i * q:(i + 1) * q if i < 3 else len(pairs)]
            if seg:
                c0, c1 = seg[0][0], seg[-1][0]
                print(f"  {name}: ctx {c0}-{c1} -> mean {statistics.mean([p[1] for p in seg]):.2f} t/s")

    print("\n-- BIG PREFILL TURNS (uncached input > %d tok) --" % BIG_PREFILL_TOK)
    for r in rows:
        if r["input"] > BIG_PREFILL_TOK:
            pp_est = r["input"] / max(r["dur_s"] - r["out"] / DECODE_ASSUME_TPS, 0.001)
            print(f"  {r['ts']}  input={r['input']} out={r['out']} dur={r['dur_s']:.1f}s "
                  f"-> pp~{pp_est:.0f} t/s (rough)")

    if aborts:
        print("\n-- ABORTS --")
        for ts, dur_s, inp, out in aborts:
            print(f"  {ts}  dur={dur_s:.1f}s  in={inp} out={out}  (mid-generation stop)")
    print()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    for path in sys.argv[1:]:
        if not os.path.isfile(path):
            print(f"MISSING: {path}")
            sys.exit(1)
        analyze(path)


if __name__ == "__main__":
    main()
