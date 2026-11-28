# Agent architecture - B20

Independent business verification drives the constrained controller. Model decisions are bound to trusted observed revisions, and only fixed recovery actions are admitted. The process backend controls a disposable child worker and fixed release/config files. The bounded watchdog opens a fresh controller on failed verification, without receiving the fault label; it resumes monitoring after recovery or stops on escalation/budget exhaustion. The Groq adapter uses strict action-only output, session request bounds, usage receipts and best-effort incident scrubbing. Hybrid remains an optional experiment, not the default.

See [README](README.md), [SAFETY](SAFETY.md), [B16](docs/B16_PROCESS_RECOVERY.md), [B17](docs/B17_AUTONOMOUS_WATCHDOG.md), [B18](docs/B18_COMPOUND_AND_BASELINE.md), [B19](docs/B19_SAFETY_AND_REPLAY.md) and [B20](docs/B20_HYBRID_EXPERIMENT.md). Historical notes below describe their own checkpoints.

---

## Historical architecture notes (B03-B14)

Track: Developer Workflow. Goal: unattended first response for a synthetic order service.

Controller observes, checks business evidence, obtains a bounded decision, validates schema and revision, applies an enumerated action, checks actual committed state again. Model has no direct filesystem, SQL, shell or unrestricted network capability. `FixtureModel` is a test double. `GroqModel` is an optional live adapter; exact model selected via environment. MAIN-PC live GPT-OSS 120B recovery verified; repeated matrix B12 passed 15/15 synthetic cases. The Groq response schema is action-only; the adapter binds the action to the revision captured before the provider call. Verifier uses a separate SQLite connection after submission and checks original records. The CLI now uses authenticated real loopback HTTP for health and order probes, then verifies committed SQLite independently. Recovery changes simulated fault state, not real binaries or deployment infrastructure. Groq mocked transport contract tests are separate from live model execution.

B03: loopback monitor uses a local HTTP server and bounded in-memory event snapshots; controller and recovery admission remain in the same process. The stop request is fenced against recovery commits using a lock and schedules cooperative cancellation on the controller event loop. Single-use controller; no arbitrary execution endpoint.

B04 benchmark: `python -m tools.benchmark --output tests/local-benchmark.json` (fresh output only). Internal fixtures and HTTP-only negative control; never describe these as Trap Pack or live LLM results. See README and SAFETY for open gates.

B06: optional live adapter scrubs common inline credential assignments and bearer values before sending untrusted incident text. Official Trap Pack inputs are tested as recovery context, not generic PR review/CI repair/docs tasks. See tests/trap-pack/RESULTS.md. B14 live scoped recovery 3/3; mock transport checks local canary redaction, not provider-side retention.
