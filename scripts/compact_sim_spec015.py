# SPEC015 compact simulation probe - quantifies the post-auto-compact stall
# pi sees on this rig. Three timed phases against the running server:
#   1. COLD FILL   - first long prompt (fresh server, no cache)
#   2. WARM APPEND - same history + one new line (prefix cache hit, delta only)
#   3. COMPACT SIM - same-length history with a rewritten opening (cache miss
#                    from the first differing token -> full cold re-prefill),
#                    which is what pi's auto-compact produces on the server.
# Execution mechanics only; frozen gates live in
# specs/SPEC015-CTX-CEILING/TEST_SPEC.md (cell S15-F).
# Usage: uv run python scripts/compact_sim_spec015.py <lines> <out_prefix>
import json
import sys
import time
import urllib.request

FILLER_A = (
    "line %05d: the quick brown fox jumps over the lazy dog "
    "while the router hums in the next room"
)
FILLER_B = (
    "line %05d: a pale silver owl glides over the sleeping dog "
    "while the router hums in the next room"
)


def post(content, max_tokens, timeout_s=3600):
    body = {
        "messages": [{"role": "user", "content": content}],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "seed": 6700,
    }
    t0 = time.time()
    req = urllib.request.Request(
        "http://127.0.0.1:8080/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        result = json.load(resp)
    return result, time.time() - t0


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: compact_sim_spec015.py <lines> <out_prefix>")
        return 2
    lines = int(sys.argv[1])
    text_a = "\n".join(FILLER_A % (i + 1) for i in range(lines))
    text_b = "\n".join(FILLER_B % (i + 1) for i in range(lines))

    r1, w1 = post(text_a + "\n\nReply with the single word: done.", 64)
    print("PHASE1_COLD_FILL_PROMPT_TOKENS=%d WALL_S=%.1f PP_TPS=%.2f" % (
        r1["usage"]["prompt_tokens"], w1, r1["usage"]["prompt_tokens"] / w1))

    r2, w2 = post(
        text_a + "\nline %05d: the fox is back for one more pass\n\nReply with the single word: done." % (lines + 1),
        64,
    )
    print("PHASE2_WARM_APPEND_PROMPT_TOKENS=%d WALL_S=%.1f DELTA_TPS=%.2f" % (
        r2["usage"]["prompt_tokens"], w2,
        max(1, r2["usage"]["prompt_tokens"] - r1["usage"]["prompt_tokens"]) / w2))

    r3, w3 = post(text_b + "\n\nReply with the single word: done.", 64)
    print("PHASE3_COMPACT_SIM_PROMPT_TOKENS=%d WALL_S=%.1f PP_TPS=%.2f" % (
        r3["usage"]["prompt_tokens"], w3, r3["usage"]["prompt_tokens"] / w3))

    for name, r, w in (("phase1_cold_fill", r1, w1), ("phase2_warm_append", r2, w2), ("phase3_compact_sim", r3, w3)):
        with open(sys.argv[2] + "_" + name + ".json", "w", encoding="utf-8") as f:
            json.dump({"wall_s": round(w, 2), "usage": r["usage"],
                       "content": r["choices"][0]["message"].get("content", "")}, f, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
