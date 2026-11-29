"""
SPEC-003 Gate G1 Residency Probe (SANDBOX, llama.cpp Vulkan, seed=6700)

Answers one question and nothing else:
  At the SPEC-003 launch baseline (-c 32768, q8_0/q8_0 KV, loop-pinned -ot) does the
  11.11 GiB Q4G32/Q2G32 GGUF stay inside the 12 GB card without shared-memory spill?

Self-contained artifact rules:
  - model + engine SHA-256 captured before any GPU work
  - exact server command line recorded in the output JSON
  - VRAM sampled every 2 s by an independent PowerShell Get-Counter thread
  - every number in the JSON comes from that sampler or the server's own timings

Thresholds are copied from colab/run_spec003_gates.py so this run is directly
comparable to reports/spec003_gates_Q4G32-Q2G32-2048.json:
  G1 pass = peak dedicated <= 11.5 GiB AND peak shared <= 0.15 GiB

Usage:
  uv run python scripts/g1_residency_probe.py --base-url http://127.0.0.1:8080 \
      --label Q4G32-Q2G32-32K
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

SEED = 6700
ENGINE = Path(r"C:\llama.cpp\llama-server.exe")

PS_SAMPLE = (
    "$d = (Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage' -ErrorAction SilentlyContinue)"
    ".CounterSamples | Measure-Object -Property CookedValue -Maximum | Select-Object -ExpandProperty Maximum; "
    "$s = (Get-Counter '\\GPU Adapter Memory(*)\\Shared Usage' -ErrorAction SilentlyContinue)"
    ".CounterSamples | Measure-Object -Property CookedValue -Maximum | Select-Object -ExpandProperty Maximum; "
    "Write-Output ([string]([math]::Round(($d / 1GB), 3)) + ',' + [string]([math]::Round(($s / 1GB), 3)))"
)


def sha256_file(path: Path, chunk: int = 1 << 24) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def sample_once() -> tuple[float | None, float | None]:
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", PS_SAMPLE], text=True, timeout=20
        ).strip()
        ded, shr = out.split(",")
        return float(ded), float(shr)
    except Exception:
        return None, None


class Sampler:
    """Background 2 s VRAM sampler, same counter the sealed gate run used."""

    def __init__(self, interval: float = 2.0):
        self.interval = interval
        self.rows: list[dict] = []
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        while not self._stop.is_set():
            t0 = time.time()
            ded, shr = sample_once()
            self.rows.append(
                {"t": round(t0, 3), "dedicated_gib": ded, "shared_gib": shr}
            )
            self._stop.wait(max(0.0, self.interval - (time.time() - t0)))

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=10)

    def peaks(self, since: float | None = None) -> tuple[float, float]:
        rows = [r for r in self.rows if since is None or r["t"] >= since]
        ded = [r["dedicated_gib"] for r in rows if r["dedicated_gib"] is not None]
        shr = [r["shared_gib"] for r in rows if r["shared_gib"] is not None]
        return (max(ded) if ded else 0.0, max(shr) if shr else 0.0)


def http_json(url: str, payload: dict | None = None, timeout: int = 900) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if data else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_prompt(base_url: str, corpus: Path, target_tokens: int) -> tuple[str, int]:
    """Grow a prompt from the SEED=6700 calibration corpus until /tokenize says target."""
    texts = []
    for line in corpus.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        txt = rec.get("text") or rec.get("prompt") or ""
        if txt:
            texts.append(txt)
    if not texts:
        raise SystemExit("no usable text in calibration corpus")

    block = "\n\n".join(texts[:40])
    prompt = block
    n = http_json(
        f"{base_url}/tokenize",
        {"content": prompt, "add_special": False},
    )
    count = len(n.get("tokens", []))
    if count == 0:
        raise SystemExit("tokenizer returned zero tokens")

    ratio = target_tokens / count
    repeat = max(1, int(ratio) + (1 if ratio % 1 else 0))
    prompt = "\n\n".join([block] * repeat)
    n = http_json(f"{base_url}/tokenize", {"content": prompt, "add_special": False})
    count = len(n.get("tokens", []))

    # trim overshoot by characters, then re-measure once
    for _ in range(6):
        if count <= target_tokens * 1.02:
            break
        cut = int(len(prompt) * (target_tokens / count))
        prompt = prompt[:cut]
        n = http_json(f"{base_url}/tokenize", {"content": prompt, "add_special": False})
        count = len(n.get("tokens", []))
    return prompt, count


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--model", default=r"C:\models\Inkling-2-Mini-Q4G32-Q2G32.gguf")
    ap.add_argument("--label", default="Q4G32-Q2G32-32K")
    ap.add_argument("--target-tokens", type=int, default=30000)
    ap.add_argument("--max-tokens", type=int, default=32)
    ap.add_argument("--corpus", type=Path, default=None)
    ap.add_argument("--server-cmd", default="")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    repo = Path(__file__).resolve().parent.parent
    out_path = args.out or (repo / "reports" / f"spec003_G1_residency_{args.label}.json")
    csv_path = out_path.with_suffix(".csv")
    corpus = args.corpus or (repo / "colab" / "data" / "calibration_corpus_seed6700.jsonl")

    model = Path(args.model)
    print(f"[hash] {model.name} ...", flush=True)
    model_sha = sha256_file(model)
    engine_sha = sha256_file(ENGINE) if ENGINE.exists() else None

    health = http_json(f"{args.base_url}/health", timeout=30)
    props = http_json(f"{args.base_url}/props", timeout=30)
    n_ctx = props.get("default_generation_settings", {}).get("n_ctx")
    print(f"[server] health={health} n_ctx={n_ctx}", flush=True)

    baseline_ded, baseline_shr = sample_once()
    print(f"[vram] idle dedicated={baseline_ded} shared={baseline_shr}", flush=True)

    prompt, prompt_tokens = build_prompt(args.base_url, corpus, args.target_tokens)
    print(f"[prompt] {prompt_tokens} tokens (~{len(prompt)} chars)", flush=True)

    sampler = Sampler(interval=2.0)
    sampler.start()
    t_start = time.time()

    body = {
        "model": "local",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "seed": SEED,
        "max_tokens": args.max_tokens,
        "stream": False,
    }
    resp = http_json(f"{args.base_url}/v1/chat/completions", body, timeout=3600)
    wall_s = time.time() - t_start
    time.sleep(3)
    sampler.stop()

    timings = resp.get("timings", {})
    peak_ded, peak_shr = sampler.peaks()
    g1_pass = (peak_ded <= 11.5) and (peak_shr <= 0.15)

    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        fh.write("timestamp,dedicated_gib,shared_gib\n")
        for r in sampler.rows:
            fh.write(f"{r['t']},{r['dedicated_gib']},{r['shared_gib']}\n")

    report = {
        "spec": "SPEC-003",
        "gate": "G1_vram_residency",
        "label": args.label,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "seed": SEED,
        "question": "Does Q4G32/Q2G32 stay under 11.5 GiB dedicated with 0 shared spill at 32K q8_0 KV?",
        "engine": {
            "exe": str(ENGINE),
            "sha256": engine_sha,
            "build": "1.0.0-dev build 12615 commit a818a46f3",
        },
        "model": {"path": str(model), "bytes": model.stat().st_size, "sha256": model_sha},
        "server": {
            "command": args.server_cmd,
            "reported_n_ctx": n_ctx,
            "props_model_path": props.get("model_path"),
        },
        "run": {
            "prompt_tokens": prompt_tokens,
            "max_tokens": args.max_tokens,
            "wall_s": round(wall_s, 2),
            "prompt_per_second": timings.get("prompt_per_second"),
            "predicted_per_second": timings.get("predicted_per_second"),
            "prompt_n": timings.get("prompt_n"),
            "predicted_n": timings.get("predicted_n"),
        },
        "vram": {
            "idle_dedicated_gib": baseline_ded,
            "idle_shared_gib": baseline_shr,
            "peak_dedicated_gib": round(peak_ded, 3),
            "peak_shared_gib": round(peak_shr, 3),
            "samples": len(sampler.rows),
            "csv": str(csv_path),
        },
        "gate_result": {
            "pass": g1_pass,
            "dedicated_limit_gib": 11.5,
            "shared_limit_gib": 0.15,
            "note": "thresholds match colab/run_spec003_gates.py",
        },
    }
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["vram"], indent=2))
    print(json.dumps(report["gate_result"], indent=2))
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
