# Rollback Sentinel — Verify Before Recovery

Agentware 2026 · Developer Workflow · release candidate (B15).

An autonomous first responder for a **synthetic** order service. HTTP 200 can hide broken business behavior. Sentinel submits a bounded probe, reads committed SQLite state independently, asks a live model for an enumerated recovery action, binds that action to the observed revision, and verifies the actual business result. The loopback HTTP endpoint is real; deployment faults and repairs are simulated state transitions, not production operations.

## Quick start

Python 3.11+ (Windows tested on 3.13.15).

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m src --provider fixture --fault bad_release --terminal --monitor --trace traces/new-demo.jsonl
```

Open the printed loopback monitor URL. `fixture` is a deterministic test double, not AI. Use a new trace path each time. For live runs set `GROQ_API_KEY` and `GROQ_MODEL` in your environment (tested `openai/gpt-oss-120b`), then use `--provider groq`. Never put keys in Git; `.env.example` is a reference, not auto-loaded. Use synthetic inputs only; no paid fallback.

## Evidence at B15

| Gate | Observed result | Scope |
|---|---|---|
| Regression | 54/54 | B14, sandbox and MAIN-PC |
| Internal adversarial matrix | 28/28 | deterministic fixture, B04 |
| Repeated live matrix | 15/15 | B12, 9 recoveries, 3 healthy, 3 safe stops |
| False recovery | 0/15 | B12, synthetic faults |
| HTTP-only false healthy | 12/15 | B12 matched control, not an AI competitor |
| Live kill | PASS | B11, 0 recovery actions, unchanged revision |
| Dashboard | PASS | B13 Chrome fixture recovery/kill and separate live recovery |
| Trap Pack | 3/3 scoped recovery | B14, **zero full original-task passes claimed** |

See [release evidence inventory](docs/B15_RELEASE_EVIDENCE.md), [security audit](docs/B14_SECURITY_AUDIT_20261128.md), and [Trap Pack results](tests/trap-pack/RESULTS.md). Raw MAIN-PC JSON/JSONL evidence is included in [evidence/main-pc](evidence/main-pc), with a [SHA-256 inventory](evidence/main-pc/MANIFEST.json). Historical failures are retained. Screenshots remain local pending visual review. No third-party security certification, production validation or hidden-test claim.

## Reproduce the evidence

With a configured authorized Groq model:

```sh
python -m tools.live_reliability --provider groq --rounds 3 --output traces/new-matrix
python -m tools.live_kill --output traces/new-kill
python -m tools.trap_pack --provider groq --output traces/new-traps
```

All output paths must be new. `python -m tools.browser_qa` is optional browser QA; requires Playwright and a locally permitted Chromium executable. The monitor is loopback-only; do not expose it through a tunnel. Stop fences further recovery commits and cancels the local cooperative model task. HTTP 202 means the stop request was accepted, not that remote inference was terminated. An already admitted action can commit before acceptance. See [SAFETY.md](SAFETY.md).

## Limitations

No unrestricted shell, Git, SQL, filesystem, arbitrary outbound requests or production tools are exposed to the model. Only synthetic incident data is permitted; redaction is best-effort and not general DLP. The separate oracle shares the test harness. The agent does not review PRs, repair actual CI pipelines, or edit documentation; official Trap Pack runs exercise its narrower recovery workflow. No original-task success is claimed.

Trap inputs: **Agentware 2026 Trap Pack, Hackathon Raptors**, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Unchanged Developer Workflow inputs; organizer answer key and answer manifest are excluded.
