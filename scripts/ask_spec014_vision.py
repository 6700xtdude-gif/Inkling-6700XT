# SPEC014 vision probe - send one local image to the running llama-server
# (127.0.0.1:8080) via the OpenAI-compatible chat endpoint and dump the raw
# JSON reply. Execution mechanics only; the frozen prompt, seed, and gates
# live in specs/SPEC014-CAVELING-VISION/TEST_SPEC.md.
# Usage: uv run python scripts/ask_spec014_vision.py <image_path> <out_json> [max_tokens]
import base64
import json
import sys
import urllib.request

PROMPT = (
    "Describe this image. List every shape you see with its color, "
    "then quote any text in the image exactly."
)

def main() -> int:
    if len(sys.argv) not in (3, 4):
        print("usage: ask_spec014_vision.py <image_path> <out_json> [max_tokens]")
        return 2
    max_tokens = int(sys.argv[3]) if len(sys.argv) == 4 else 512
    with open(sys.argv[1], "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("ascii")
    body = {
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": PROMPT},
                    {
                        "type": "image_url",
                        "image_url": {"url": "data:image/jpeg;base64," + img_b64},
                    },
                ],
            }
        ],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "seed": 6700,
    }
    req = urllib.request.Request(
        "http://127.0.0.1:8080/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        result = json.load(resp)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(result["choices"][0]["message"]["content"])
    return 0

if __name__ == "__main__":
    sys.exit(main())
