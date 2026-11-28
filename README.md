# Rollback Sentinel — Verify Before Recovery

Agentware 2026 | Developer Workflow | candidate B21 (owned-process recovery).

An autonomous first responder for a **synthetic** order service. HTTP 200 can hide broken business behavior. Sentinel submits a bounded probe, reads committed SQLite state independently, asks a live model for an enumerated recovery action, binds that action to the observed revision, and verifies the actual business result. The owned-process backend runs a real local HTTP worker, switches actual release modules, restores a real config file and restarts its own worker. Faults and orders are deliberately synthetic; no production integration. The original synthetic-state backend remains available.

## Quick start

Python 3.11+ (Windows tested on 3.13.15).

```sh
python -m pip install -r requirements.txt
python -m tools.verify_evidence
python -m pytest -q
python -m src --backend process --provider fixture --fault bad_release --terminal --monitor --trace traces/new-demo.jsonl
```

Open the printed loopback monitor URL. `fixture` is a deterministic test double, not AI. Use a new trace path each time. For live runs set `GROQ_API_KEY` and `GROQ_MODEL` in your environment (tested `openai/gpt-oss-120b`), then use `--provider groq`. Never put keys in Git; `.env.example` is a reference, not auto-loaded. Use synthetic inputs only; no paid fallback.

## Judge walkthrough

1. Start the owned-process demo above. Observe HTTP 200 while business verification fails, followed by actual worker PID/release changes and successful independent verification.
2. Run the bounded watchdog: python -m tools.watchdog_demo --provider fixture --scenario two-incidents --output traces/new-watch
3. With authorized Groq credentials: python -m tools.live_kill --backend process --output traces/new-kill. The authenticated stop request follows the real provider request body. Local cancellation is not remote inference termination.
4. Inspect the matched baseline and audit replay using commands in the linked documents.

## Current evidence (B16-B21)

| Capability | Observed result | Details |
|---|---|---|
| Real worker/file recovery | 10/10 final live matrix; B19 5/5 retest | [B16](docs/B16_PROCESS_RECOVERY.md) |
| Autonomous monitoring | 3/3 strict live scenarios; two sequential recoveries | [B17](docs/B17_AUTONOMOUS_WATCHDOG.md) |
| Compound faults | 6/6 rules and 6/6 Groq; rules faster | [B18](docs/B18_COMPOUND_AND_BASELINE.md) |
| Safety and replay | 2/2 live process kill; 3-decision replay without LLM | [B19](docs/B19_SAFETY_AND_REPLAY.md) |
| Minimal recovery experiment | V2 hybrid 2/2 vs frozen rules 1/2; V1 hybrid 1/2 | [B20](docs/B20_HYBRID_EXPERIMENT.md) |
| Fresh environment | 87/87 credential-free tests; live process 5/5, kill and watchdog retested | [B21](docs/B21_JUDGE_ACCEPTANCE.md) |

Hybrid is an experimental harness, not the default recovery policy. These small designed evaluations are not hidden tests, independent certification or population accuracy estimates. Usage estimates are not actual billing or account spend caps. B20 is a post-tuning retest, not a holdout.

## Historical evidence at B15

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
