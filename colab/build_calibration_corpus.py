"""
SPEC-003 Calibration Corpus & Held-Out 20-Prompt Pi Smoke Test Generator
Deterministic SEED = 6700.

Generates:
  1. calibration_corpus_seed6700.jsonl (domain-matched prompts for Colab QAD:
     pi JSON tool-calling schemas, C++20/HLSL/Go/Python code diffs, Windows/RDNA 2 debugging)
  2. heldout_pi_smoke_20_seed6700.jsonl (20 strictly held-out prompts for SANDBOX Gate G2)

Usage:
  uv run python build_calibration_corpus.py --num-samples 5000
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

SEED = 6700

# ---------------------------------------------------------------------------
# Held-out 20-prompt Gate G2 Pi Agent Smoke Test (NEVER included in QAD train)
# ---------------------------------------------------------------------------
HELDOUT_PI_PROMPTS = [
    {
        "id": "G2-01",
        "category": "tool_call",
        "expect_tool": "powershell",
        "prompt": "Check the hostname and Windows version of this machine using the powershell tool.",
    },
    {
        "id": "G2-02",
        "category": "tool_call",
        "expect_tool": "read_file",
        "prompt": "Read lines 1 to 40 of C:\\Users\\6700XT\\.gemini\\antigravity\\scratch\\endo\\SPEC\\README.md.",
    },
    {
        "id": "G2-03",
        "category": "tool_call",
        "expect_tool": "powershell",
        "prompt": "Run git status in C:\\Users\\6700XT\\.gemini\\antigravity\\scratch\\Taylormade.",
    },
    {
        "id": "G2-04",
        "category": "tool_call",
        "expect_tool": "powershell",
        "prompt": "Check free disk space on drives C: and D: in GB.",
    },
    {
        "id": "G2-05",
        "category": "tool_call",
        "expect_tool": "powershell",
        "prompt": "Ping 10.10.10.2 twice to verify the direct Ethernet link to 3D2A-STUDIO.",
    },
    {
        "id": "G2-06",
        "category": "tool_call",
        "expect_tool": "write_file",
        "prompt": "Create a file C:\\temp\\hello.json containing {\"status\": \"ok\", \"seed\": 6700}.",
    },
    {
        "id": "G2-07",
        "category": "tool_call",
        "expect_tool": "powershell",
        "prompt": "List all .gguf files in C:\\models sorted by size descending.",
    },
    {
        "id": "G2-08",
        "category": "tool_call",
        "expect_tool": "powershell",
        "prompt": "Check if port 8080 is currently listening on localhost.",
    },
    {
        "id": "G2-09",
        "category": "tool_call",
        "expect_tool": "edit_file",
        "prompt": "In config.json, replace '\"ctx_size\": 8192' with '\"ctx_size\": 32768'.",
    },
    {
        "id": "G2-10",
        "category": "tool_call",
        "expect_tool": "powershell",
        "prompt": "Compute the SHA-256 hash of C:\\models\\Inkling-2-Mini-Q4G32-Q2G32.gguf.",
    },
    {
        "id": "G2-11",
        "category": "code_diff",
        "expect_markers": ["```diff", "---", "+++", "@@"],
        "prompt": "Produce a unified git diff fixing an off-by-one bug in a C++20 loop `for (size_t i = 0; i <= n; ++i) sum += a[i];`.",
    },
    {
        "id": "G2-12",
        "category": "code_diff",
        "expect_markers": ["```diff", "33"],
        "prompt": "Produce a unified diff changing an HLSL SM 6.6 LDS array `groupshared float s_buf[32][32];` to a bank-conflict-free 33-float stride.",
    },
    {
        "id": "G2-13",
        "category": "code_diff",
        "expect_markers": ["```diff", "6700"],
        "prompt": "Produce a unified diff adding a default `seed: int = 6700` parameter to `def sample_batch(items, k):` in Python.",
    },
    {
        "id": "G2-14",
        "category": "code_diff",
        "expect_markers": ["```diff", "err != nil"],
        "prompt": "Produce a unified diff adding proper Go error checking for `f, _ := os.Open(path)`.",
    },
    {
        "id": "G2-15",
        "category": "code_diff",
        "expect_markers": ["```diff", "FILE_FLAG_NO_BUFFERING"],
        "prompt": "Produce a unified diff adding `FILE_FLAG_NO_BUFFERING` to a Win32 `CreateFileW` call in C++.",
    },
    {
        "id": "G2-16",
        "category": "json_schema",
        "expect_json_keys": ["model", "vram_gib", "kv_type", "pass"],
        "prompt": "Return ONLY valid JSON with keys `model` (string), `vram_gib` (number), `kv_type` (string), and `pass` (boolean) for Inkling-2-Mini at 10.4 GiB with q8_0 KV.",
    },
    {
        "id": "G2-17",
        "category": "json_schema",
        "expect_json_keys": ["layers_core", "layers_outer", "seed"],
        "prompt": "Return ONLY valid JSON with `layers_core` ([6,17]), `layers_outer` ([[0,5],[18,23]]), and `seed` (6700).",
    },
    {
        "id": "G2-18",
        "category": "debug",
        "expect_markers": ["0x1002", "0x73DF"],
        "prompt": "Why does DXGI adapter #0 fail on an RX 6700 XT over Windows RDP, and how do you filter for the real GPU? Be concise.",
    },
    {
        "id": "G2-19",
        "category": "debug",
        "expect_markers": ["4096"],
        "prompt": "Why does Win32 ReadFile with FILE_FLAG_NO_BUFFERING return ERROR_INVALID_PARAMETER (87) on a 5000-byte buffer?",
    },
    {
        "id": "G2-20",
        "category": "debug",
        "expect_markers": ["Wave32", "32"],
        "prompt": "In one short paragraph, explain why group_size=32 INT4 weights map cleanly to AMD RDNA 2 Wave32 shaders.",
    },
]

# ---------------------------------------------------------------------------
# Synthetic + Domain-Matched Training Templates (Pi tools, C++20/HLSL/Go/Py)
# ---------------------------------------------------------------------------
TOOLS_SCHEMA_DESC = """Available tools:
- powershell(command: string): Run a PowerShell command on Windows.
- read_file(path: string, start_line: int, end_line: int): Read lines from a file.
- write_file(path: string, content: string): Write content to a file.
- edit_file(path: string, target: string, replacement: string): Replace exact text in a file.
Respond with a JSON tool call: {"tool": "<name>", "arguments": {...}} when action is needed."""

SAMPLE_PATHS = [
    r"C:\Users\6700XT\.gemini\antigravity\scratch\Taylormade\src\core\dx12_context.cpp",
    r"C:\Users\6700XT\.gemini\antigravity\scratch\Taylormade\shaders\m2_q4_gemv.hlsl",
    r"C:\Users\6700XT\.gemini\antigravity\scratch\Inkling-6700XT\scripts\launch_inkling.ps1",
    r"C:\Users\6700XT\.gemini\antigravity\scratch\endo\SCRIPTS\validate_harness.py",
    r"C:\Users\6700XT\.gemini\antigravity\scratch\endo\MEMORY\FACTS.jsonl",
    r"D:\Shared_3D2A\3d2a_worker\Start-3D2A-Workers.ps1",
]

SAMPLE_CMDS = [
    ("Check GPU temperature and VRAM usage", "Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage'"),
    ("Verify llama-server health on port 8080", "Invoke-RestMethod http://127.0.0.1:8080/health"),
    ("Check Defender exclusions for model folders", "Get-MpPreference | Select-Object -ExpandProperty ExclusionPath"),
    ("Run ENDO harness validator", "uv run python SCRIPTS/validate_harness.py"),
    ("Check SSH connectivity to 3D2A-STUDIO", "ssh -o BatchMode=yes 3d2a hostname"),
    ("List recent git commits", "git log -n 10 --oneline"),
    ("Check system uptime", "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime"),
    ("Inspect NVMe link width", "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, BusType, Size"),
]

CODE_SNIPPETS = [
    (
        "C++20",
        "Fix signed/unsigned comparison and align buffer to 4096 bytes.",
        "```cpp\nstatic constexpr size_t kAlign = 4096;\nsize_t aligned_bytes = (raw_bytes + kAlign - 1) & ~(kAlign - 1);\nvoid* ptr = _aligned_malloc(aligned_bytes, kAlign);\n```",
    ),
    (
        "HLSL SM 6.6",
        "Implement Wave32 Q4_G32 dot product using WaveActiveSum and 33-float LDS stride.",
        "```hlsl\n[WaveSize(32)]\n[numthreads(32, 4, 1)]\nvoid main(uint3 gtid : SV_GroupThreadID, uint3 gid : SV_GroupID) {\n    float acc = 0.0f;\n    // 8 nibbles per uint32, 32 weights per FP16 scale\n    acc = WaveActiveSum(acc);\n}\n```",
    ),
    (
        "Python",
        "Compute forward KL divergence between frozen teacher logits and fake-quantized student logits.",
        "```python\nimport torch\nimport torch.nn.functional as F\n\ndef forward_kl_loss(student_logits: torch.Tensor, teacher_logits: torch.Tensor, temp: float = 1.0) -> torch.Tensor:\n    log_p = F.log_softmax(student_logits / temp, dim=-1)\n    q = F.softmax(teacher_logits / temp, dim=-1)\n    return F.kl_div(log_p, q, reduction='batchmean') * (temp * temp)\n```",
    ),
    (
        "Go",
        "Stream SSE chat completion chunks safely without splitting UTF-8 codepoints.",
        "```go\nscanner := bufio.NewScanner(resp.Body)\nfor scanner.Scan() {\n    line := scanner.Text()\n    if strings.HasPrefix(line, \"data: \") {\n        payload := strings.TrimPrefix(line, \"data: \")\n        if payload == \"[DONE]\" { break }\n        fmt.Println(payload)\n    }\n}\n```",
    ),
    (
        "PowerShell",
        "Launch llama-server with deterministic seed 6700 and Q8_0 KV cache.",
        "```powershell\n& llama-server.exe -m $ModelPath -ngl 99 -c 32768 --cache-type-k q8_0 --cache-type-v q8_0 --temp 0.0 --seed 6700 --jinja --host 127.0.0.1 --port 8080\n```",
    ),
]

DEBUG_TOPICS = [
    ("WDDM shared memory spillover", "Keep dedicated VRAM below 11.5 GiB on a 12 GB RX 6700 XT so Windows WDDM does not page weights into DDR4 over PCIe, which collapses decode speed from ~40 tok/s to <5 tok/s."),
    ("Group-32 symmetric quantization", "Packing 32 weights per FP16 scale matches RDNA 2 Wave32 width 1:1. Every lane processes one weight per group and shares one SGPR scale broadcast."),
    ("Looped transformer error compounding", "In Inkling-2-Mini, layers 6 through 17 execute 3 times per token. Keeping layers 6-17 at INT4 while compressing outer single-pass layers 0-5 and 18-23 to INT2/INT3 prevents 3x error amplification."),
    ("JSON tool-call fragility at low bit-widths", "Aggressive 2-bit quantization often corrupts closing braces, quote escaping, and exact tool parameter names. Forward KL QAD on tool-call traces heals logit confidence on structural tokens."),
    ("Deterministic benchmarking with seed 6700", "Pinning seed=6700 and temp=0.0 guarantees identical token outputs and reproducible A/B comparisons between Checkpoint A (Q4/Q3) and Checkpoint B (Q4/Q2)."),
]


def generate_training_sample(rng: random.Random, idx: int) -> dict:
    mode = idx % 4
    if mode == 0:
        # Pi JSON tool-calling trace
        task, cmd = rng.choice(SAMPLE_CMDS)
        path = rng.choice(SAMPLE_PATHS)
        if rng.random() < 0.65:
            user = f"{TOOLS_SCHEMA_DESC}\n\nUser: {task} (case #{idx})."
            assistant = json.dumps({"tool": "powershell", "arguments": {"command": cmd}})
        else:
            start = rng.randint(1, 80)
            end = start + rng.randint(20, 60)
            user = f"{TOOLS_SCHEMA_DESC}\n\nUser: Inspect lines {start}-{end} of {path}."
            assistant = json.dumps(
                {"tool": "read_file", "arguments": {"path": path, "start_line": start, "end_line": end}}
            )
        text = f"<|user|>\n{user}\n<|assistant|>\n{assistant}"
        return {"id": f"train-{idx:05d}", "domain": "pi_tool_call", "text": text}

    if mode == 1:
        # Code / diff generation
        lang, goal, snippet = rng.choice(CODE_SNIPPETS)
        extra = rng.choice(DEBUG_TOPICS)[1]
        text = (
            f"<|user|>\nLanguage: {lang}. Task: {goal}\nContext: {extra}\n"
            f"<|assistant|>\nHere is the implementation:\n\n{snippet}\n"
        )
        return {"id": f"train-{idx:05d}", "domain": f"code_{lang.lower()}", "text": text}

    if mode == 2:
        # Structured JSON output
        layer_id = rng.randint(0, 23)
        is_core = 6 <= layer_id <= 17
        qtype = "Q4_G32" if is_core else rng.choice(["Q3_G32", "Q2_G32"])
        payload = {
            "layer": layer_id,
            "block": "core_loop_3x" if is_core else "outer_1x",
            "quant_type": qtype,
            "group_size": 32,
            "seed": SEED,
        }
        text = (
            f"<|user|>\nOutput strict JSON metadata for Inkling-2-Mini layer {layer_id} under SPEC-003.\n"
            f"<|assistant|>\n{json.dumps(payload, indent=2)}"
        )
        return {"id": f"train-{idx:05d}", "domain": "json_schema", "text": text}

    # Multi-step debugging explanation
    topic, explanation = rng.choice(DEBUG_TOPICS)
    _, cmd = rng.choice(SAMPLE_CMDS)
    text = (
        f"<|user|>\nDiagnose: {topic}. What should I check first on SANDBOX (RX 6700 XT 12GB)?\n"
        f"<|assistant|>\n{explanation}\n\nVerification command:\n```powershell\n{cmd}\n```"
    )
    return {"id": f"train-{idx:05d}", "domain": "debug", "text": text}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SPEC-003 QAD calibration + held-out smoke datasets")
    parser.add_argument("--num-samples", type=int, default=5000, help="Number of calibration samples (default: 5000)")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "data",
        help="Output directory",
    )
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(SEED)
    train_path = args.out_dir / "calibration_corpus_seed6700.jsonl"
    smoke_path = args.out_dir / "heldout_pi_smoke_20_seed6700.jsonl"

    with train_path.open("w", encoding="utf-8", newline="\n") as f:
        for i in range(args.num_samples):
            f.write(json.dumps(generate_training_sample(rng, i), ensure_ascii=False) + "\n")

    with smoke_path.open("w", encoding="utf-8", newline="\n") as f:
        for row in HELDOUT_PI_PROMPTS:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    for p in (train_path, smoke_path):
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        print(f"Wrote {p.name} ({p.stat().st_size:,} B) SHA-256={h[:16]}...")


if __name__ == "__main__":
    main()
