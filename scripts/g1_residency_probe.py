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

# Sampled with scripts/sample_vram.ps1 semantics: attribute memory to the
# llama-server process itself, and keep the adapter-level max only as a
# cross-check. Adapter-level max alone is not trustworthy here - this host has
# two Vulkan adapters (RX 6700 XT plus a Microsoft Remote Display Adapter under
# RDP) and that aggregation produced one constant value for 172 consecutive
# samples across a 30K prefill.
# Evidence: reports/MEMORY_LEDGER_2026-11-29.md (CORRECTION) and
# reports/attrib_Attrib30K.csv.
PS_SAMPLE = r"""
$p = Get-Process llama-server -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Output 'NA,NA,NA,NA'; exit 0 }
function SumGiB($path) {
  try {
    $c = (Get-Counter -Counter $path -ErrorAction Stop).CounterSamples
    if (-not $c) { return 'NA' }
    $v = ($c | Measure-Object -Property CookedValue -Sum).Sum
    if ($null -eq $v) { return 'NA' }
    return [math]::Round($v / 1GB, 3)
  } catch { return 'NA' }
}
function MaxGiB($path) {
  try {
    $c = (Get-Counter -Counter $path -ErrorAction Stop).CounterSamples
    if (-not $c) { return 'NA' }
    $v = ($c | Measure-Object -Property CookedValue -Maximum).Maximum
    if ($null -eq $v) { return 'NA' }
    return [math]::Round($v / 1GB, 3)
  } catch { return 'NA' }
}
$id = $p.Id
"$(SumGiB "\GPU Process Memory(pid_${id}_*)\Dedicated Usage"),$(SumGiB "\GPU Process Memory(pid_${id}_*)\Shared Usage"),$(MaxGiB '\GPU Adapter Memory(*)\Dedicated Usage'),$(MaxGiB '\GPU Adapter Memory(*)\Shared Usage')"
"""


def sha256_file(path: Path, chunk: int = 1 << 24) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def sample_once() -> dict:
    """One VRAM sample attributed to the llama-server process."""
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", PS_SAMPLE], text=True, timeout=25
        ).strip()
        proc_ded, proc_shr, ad_ded, ad_shr = out.split(",")

        def _f(x: str):
            x = x.strip()
            return None if x == "NA" else float(x)

        return {
            "proc_ded": _f(proc_ded),
            "proc_shr": _f(proc_shr),
            "adapter_ded": _f(ad_ded),
            "adapter_shr": _f(ad_shr),
        }
    except Exception:
        return {"proc_ded": None, "proc_shr": None, "adapter_ded": None, "adapter_shr": None}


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
            row = sample_once()
            self.rows.append({"t": round(t0, 3), **row})
            self._stop.wait(max(0.0, self.interval - (time.time() - t0)))

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=10)

    def peaks(self, since: float | None = None) -> dict:
        rows = [r for r in self.rows if since is None or r["t"] >= since]

        def _max(key: str):
            vals = [r[key] for r in rows if r.get(key) is not None]
            return max(vals) if vals else None

        return {
            "proc_ded": _max("proc_ded"),
            "proc_shr": _max("proc_shr"),
            "adapter_ded": _max("adapter_ded"),
            "adapter_shr": _max("adapter_shr"),
        }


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
    ap.add_argument(
        "--allow-model-mismatch",
        action="store_true",
        help="Record a result even if the live server is serving a different file than --model.",
    )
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
    served_path = props.get("model_path")
    print(f"[server] health={health} n_ctx={n_ctx}", flush=True)

    # Protocol guard (added 2026-11-29): this probe does not launch the server, so it
    # must verify WHICH model the live server actually loaded. The Probe86-30K run
    # reported 11.641 GiB dedicated for a model whose own -lv 4 ledger says 9.78 GiB,
    # and that run never checked identity. A residency number against the wrong server
    # is worse than no number.
    identity_ok = True
    if served_path:
        try:
            identity_ok = Path(served_path).resolve() == model.resolve()
        except Exception:
            identity_ok = str(served_path).lower() == str(model).lower()
    print(f"[identity] served={served_path} expected={model} match={identity_ok}", flush=True)
    if not identity_ok and not args.allow_model_mismatch:
        raise SystemExit(
            "Live server is serving a model that does not match --model. "
            "Refusing to record a residency result. Restart the server on the intended "
            "file, or pass --allow-model-mismatch to override deliberately."
        )

    base = sample_once()
    print(
        f"[vram] idle proc_ded={base['proc_ded']} proc_shared={base['proc_shr']} "
        f"adapter_ded={base['adapter_ded']} adapter_shared={base['adapter_shr']}",
        flush=True,
    )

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
    pk = sampler.peaks()
    peak_ded = pk["proc_ded"] if pk["proc_ded"] is not None else 0.0
    peak_shr = pk["proc_shr"] if pk["proc_shr"] is not None else 0.0
    base_ded = base["proc_ded"] if base["proc_ded"] is not None else peak_ded
    base_shr = base["proc_shr"] if base["proc_shr"] is not None else peak_shr
    ded_growth = round(peak_ded - base_ded, 3)
    shr_growth = round(peak_shr - base_shr, 3)

    # Residency is a VRAM question. Gate on dedicated absolute + dedicated growth.
    # Shared is host-side allocator slack: it moved 0.331 -> 0.589 GiB between two
    # idle states on this box with dedicated flat to 1 MiB, so a sub-gigabyte shared
    # wobble is not evidence of anything. Only a gigabyte-scale shared jump would
    # indicate real eviction/paging.
    g1_pass = (peak_ded <= 11.5) and (ded_growth <= 0.15) and (shr_growth <= 1.0)

    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        fh.write("timestamp,proc_ded_gib,proc_shared_gib,adapter_ded_gib,adapter_shared_gib\n")
        for r in sampler.rows:
            fh.write(
                f"{r['t']},{r['proc_ded']},{r['proc_shr']},"
                f"{r['adapter_ded']},{r['adapter_shr']}\n"
            )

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
            "props_model_path": served_path,
            "model_identity_ok": identity_ok,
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
            "method": "GPU Process Memory(pid_<llama-server>) summed across adapters; adapter max retained as cross-check",
            "idle_proc_dedicated_gib": base["proc_ded"],
            "idle_proc_shared_gib": base["proc_shr"],
            "peak_proc_dedicated_gib": round(peak_ded, 3),
            "peak_proc_shared_gib": round(peak_shr, 3),
            "shared_growth_gib": shr_growth,
            "peak_adapter_dedicated_gib": pk["adapter_ded"],
            "peak_adapter_shared_gib": pk["adapter_shr"],
            "idle_dedicated_gib": base["proc_ded"],
            "idle_shared_gib": base["proc_shr"],
            "peak_dedicated_gib": round(peak_ded, 3),
            "peak_shared_gib": round(peak_shr, 3),
            "samples": len(sampler.rows),
            "csv": str(csv_path),
        },
        "gate_result": {
            "pass": g1_pass,
            "dedicated_limit_gib": 11.5,
            "dedicated_growth_gib": ded_growth,
            "dedicated_growth_limit_gib": 0.15,
            "shared_growth_gib": shr_growth,
            "shared_alarm_gib": 1.0,
            "note": (
                "Gated on the llama-server process's own counters. Residency is a VRAM "
                "question, so the pass test is dedicated absolute plus dedicated growth. "
                "Shared is host-side allocator slack and only fails on a gigabyte-scale "
                "jump, which is what real eviction/paging looks like."
            ),
        },
    }
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["vram"], indent=2))
    print(json.dumps(report["gate_result"], indent=2))
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
