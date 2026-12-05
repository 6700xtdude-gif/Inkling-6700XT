# SPEC015 context fill probe - builds deterministic filler text, sends ONE
# chat completion (prefill does the KV fill), prints actual prompt tokens,
# wall time, and effective prefill rate. Execution mechanics only; the frozen
# flags and gates live in specs/SPEC015-CTX-CEILING/TEST_SPEC.md.
# Usage: uv run python scripts/fill_ctx_spec015.py <lines> <out_json>
import json
import sys
import time
import urllib.request

FILLER = (
    "line %05d: the quick brown fox jumps over the lazy dog "
    "while the router hums in the next room"
)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: fill_ctx_spec015.py <lines> <out_json>")
        return 2
    lines = int(sys.argv[1])
    text = "\n".join(FILLER % (i + 1) for i in range(lines))
    body = {
        "messages": [
            {"role": "user", "content": text + "\n\nReply with the single word: done."}
        ],
        "max_tokens": 64,
        "temperature": 0.0,
        "seed": 6700,
    }
    t0 = time.time()
    req = urllib.request.Request(
        "http://127.0.0.1:8080/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=3600) as resp:
        result = json.load(resp)
    wall = time.time() - t0
    ptoks = result["usage"]["prompt_tokens"]
    print("PROMPT_TOKENS=%d" % ptoks)
    print("FILL_WALL_S=%.1f" % wall)
    print("PP_TPS=%.2f" % (ptoks / wall))
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
