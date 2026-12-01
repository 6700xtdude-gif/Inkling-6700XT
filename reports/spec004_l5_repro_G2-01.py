import sys, json
sys.path.insert(0, r"C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\colab")
import run_spec003_gates as g

items = [json.loads(l) for l in open(r"C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\colab\data\heldout_pi_smoke_20_seed6700.jsonl", encoding="utf-8") if l.strip()]
it = items[0]
print("id", it["id"], "category", it["category"])
try:
    r = g.post_chat("http://127.0.0.1:8080", it["prompt"], use_tools=(it["category"] == "tool_call"), max_tokens=2048, timeout_s=180)
    print("OK finish_reason", r["choices"][0].get("finish_reason"))
    print("content", str(r["choices"][0]["message"].get("content", ""))[:300])
except Exception as e:
    print("ERR", type(e).__name__, str(e)[:300])
