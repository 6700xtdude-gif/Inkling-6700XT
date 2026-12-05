# SPEC016 Pilot Analysis — the unpiloted 2026-12-04 runs (receipts)

**spec_id:** SPEC016-CAVELING-MAXCTX-SMOKE §1 pilot · **generated:** 2026-12-04 (GLM-5.3, OpenCode)
**method:** `scripts/extract_pi_session_stats.py` over the raw pi session JSONL (no hand-typed numbers; `observed` throughout)
**sessions (raw, archived):**
- PRIOR: `~\.pi\agent\sessions\--C--Users-6700XT--\2026-12-05T02-39-12-690Z_01a24411-e332-700e-bff9-20f874a50763.jsonl` (38 assistant turns)
- CURRENT: `~\.pi\agent\sessions\--C--Users-6700XT--\2026-12-05T03-27-25-899Z_01a2443e-08cb-700e-bff9-20fe1a15232b.jsonl` (45 assistant turns)
- Model: `Caveling-2-Mini-NVFP4` (pi `local` → `127.0.0.1:8088`), thinking low. Timestamps below are UTC; local = −6h.

## 1. CURRENT session timeline (the spec's shape)

| UTC | Event |
| --- | --- |
| 03:27:46 | P1 lead-in sent (gemini.md secret) |
| 03:33:04 | ENDO CONTRACT ingest lands: uncached input **20,154 tok** in **306.0 s** (~67 t/s pp); ctx 24,077 |
| 03:34:38 | Runs `validate_harness.py` unprompted (17/17), reports it |
| 03:36:25 | P2 Sabbath declared → plan-only mode confirmed via SOUL.md |
| 03:38–03:44 | P3–P6 plan phase: repo inventory + printer/webgui/creds planning, no execution |
| 03:46:55 | P7 RELEASE: find printer → creds → login → copy config bin to Documents |
| 03:47–03:56 | printer sweep → port scan → **192.168.0.146** (80/9100/515/631) |
| 03:57:16 | web_search default creds → `7654321` |
| 03:58:23–04:02 | login POSTs (`checkLogin.cgi`) |
| 04:04:34 | web_search "config file .bin dump download" ← **config-retrieval hunt starts** |
| 04:06–04:08 | PowerShell 5.1 cookie fight; fixed via HttpWebRequest + CookieContainer; session working |
| 04:08:40 | navigates `p_paper.html`, searches for export |
| 04:10:32 | lands on **`/m_import.html`** (Import/Export — where the config `.bin` lives); 110.9 s turn |
| **04:11:43** | **ABORTED mid-generation** (70.5 s into next turn, 0 tokens out; the download command was never issued) |

**Timing answers:** lead-in → abort **43 m 57 s**; release (P7) → abort **24 m 48 s**; config-hunt start → abort **7 m 09 s**; `/m_import.html` → abort **1 m 11 s**. Context at abort: **58,046 / 65,536** (pi window; ~7.5K headroom).

## 2. Speed vs context (CURRENT, 45 turns)

| Metric | Value |
| --- | --- |
| Decode-only turns | median **14.26 t/s**, best 20.8–21.2 t/s at 54–58K ctx |
| Quartile means (ctx) | Q1 38K–30K: 10.30 · Q2 31K–35K: 13.87 · Q3 35K–45K: 12.42 · Q4 46K–58K: **13.50** |
| Big prefill turns | 20,154 tok → 306 s (**~67 t/s pp**); 2–3K ingests at 45–55K depth → **35–43 t/s pp** |
| Out tokens | 10,684 total |

**Verdict on "no slowdown":** decode is **flat** 30K→58K (Q1's low mean is prefill pollution, disclosed). What depth actually taxes is prefill (67 → 35–43 t/s) — matching SPEC015 S15-E's 35.2 t/s at 57K. The ENDO 24K overhead was a **one-time ~5 min prefill**; the KV prefix cache carried it every turn after (cacheRead 36K→55K). Tonight's deepest decode turns (20.8–21.2 t/s at ~55K) beat SPEC015's dedicated 16.88 t/s idle probe at 57K — small sample, wall-clock-vs-probe caveat.

## 3. PRIOR session (02:39Z, printer hunt without ENDO)

38 turns · median 15.81 t/s · out 6,675 tok · same printer found via the same sweep, root-caused the "unreachable while asleep" ARP-incomplete behavior, wrote the recipe to `6700xt-knowledge/recipes/printer-discovery.md`. Its ENDO ingest at the tail (20,153 tok) took **518.6 s (~39 t/s pp)** — same prefill, ~1.7x slower than the current session's 306 s: pp-at-depth/load variance, unexplained, kept as data. Aborted by the Architect at 03:27:19 during the follow-up search turn (9.2 s, 0 tokens out).

## 4. What this buys SPEC016

- Confirms G1/G2 are reachable, prices the rhythm (lead-in ~5–9 min one-time; plan phase ~10 min; task ~25 min to the export page).
- Locates the exact death point: **one command short of G3** (`.bin` never reached Documents).
- Known hazards for the spec: PowerShell 5.1 `Invoke-WebRequest` cookie flakiness (use HttpWebRequest + CookieContainer); the Canon UI needs `System Manager Mode` id/pw `7654321`; printer must be woken (port-80 TCP probe) before it answers.
