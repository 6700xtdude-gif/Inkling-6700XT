import sys, json, time
from pathlib import Path
sys.path.insert(0, r"C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\colab")
import run_spec003_gates as g

REPO = Path(r"C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT")
items = [json.loads(l) for l in (REPO / "colab" / "data" / "heldout_pi_smoke_20_seed6700.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
stamp = time.strftime("%H%M%S")
out_path = REPO / "reports" / f"spec004_L5-release_G2_SUPPLEMENT_{stamp}.json"

results = []
decode = []
for it in items:
    rec = {"id": it["id"], "category": it["category"]}
    try:
        resp = g.post_chat("http://127.0.0.1:8080", it["prompt"], use_tools=(it["category"] == "tool_call"), max_tokens=2048, timeout_s=180)
        ok, reason = g.grade_item(it, resp)
        tps = resp.get("timings", {}).get("predicted_per_second")
        if tps:
            decode.append(float(tps))
        rec.update({"pass": ok, "reason": reason, "finish_reason": resp["choices"][0].get("finish_reason"), "tok_per_s": round(tps, 2) if tps else None, "server_error": None})
    except Exception as e:
        rec.update({"pass": False, "reason": "server_error (HTTP/exception; counted FAIL in this supplement only)", "finish_reason": None, "tok_per_s": None, "server_error": f"{type(e).__name__}: {str(e)[:200]}"})
    results.append(rec)
    print(f"[{rec['id']}] {'PASS' if rec['pass'] else 'FAIL'} finish={rec['finish_reason']} | {rec['reason']} | tok/s={rec['tok_per_s']} | err={rec['server_error']}", flush=True)

passes = sum(1 for r in results if r["pass"])
summary = {
    "label": "SUPPLEMENTARY - NOT the frozen gate",
    "note": "Same prompts and grade_item as colab/run_spec003_gates.py. Frozen gate aborted at G2-01 on HTTP 500. Here each server error is recorded and counted FAIL.",
    "model": r"C:\models\Inkling-2-Mini-Jetsam-L5-outer1bit.gguf",
    "server_error_items": [r["id"] for r in results if r["server_error"]],
    "g2_pass": passes,
    "g2_total": len(results),
    "decode_mean_tok_per_s": round(sum(decode) / len(decode), 2) if decode else None,
    "results": results,
}
out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(f"G2_SUPPLEMENT {passes}/{len(results)} server_error_items={summary['server_error_items']} decode_mean={summary['decode_mean_tok_per_s']}")
print(f"Saved -> {out_path}")
