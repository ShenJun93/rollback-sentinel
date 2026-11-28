# Safety - current scope (B20)

- Authority: action-only provider schema, trusted revision binding, fixed allowlist, bounded decisions, disposable owned process/files/database. No production or arbitrary command authority.
- Verification: independent committed-order read, original-order preservation, PID/release/config receipts. Missing dependency fences all process recovery actions.
- Stop: authenticated loopback endpoint, recovery-admission fence and cooperative local cancellation. B19 live process kill passed twice with unchanged PID, revision and hashes. Already-admitted effects may complete before acceptance; synchronous probes/actions are not forcibly interrupted; remote inference termination is unproven.
- Budget: six provider attempts per model session, bounded serialized request bytes and completion tokens. Failed/cancelled attempts count; missing usage is unknown. List-rate estimate is not actual billing or account-level spend cap.
- Audit: exclusive trace creation, sequence, observed state, action receipts, verification, usage; optional trusted SHA-256 and recorded-decision replay for predefined compound cases. No authenticity claim without an independently trusted hash.
- Limits: designed faults, synthetic data, finite watchdog, no production or real external dependency recovery. Process/file effects and SQLite revision are not atomic across abrupt failure. Monitor is single-run, not watchdog-wide. Hybrid is experimental; two designed drift cases. Redaction is best-effort, not DLP. Official Trap Pack inputs were used for scoped recovery only.

See [B16](docs/B16_PROCESS_RECOVERY.md), [B17](docs/B17_AUTONOMOUS_WATCHDOG.md), [B18](docs/B18_COMPOUND_AND_BASELINE.md), [B19](docs/B19_SAFETY_AND_REPLAY.md), [B20](docs/B20_HYBRID_EXPERIMENT.md). Historical open gates below reflect their original checkpoints.

---

## Historical safety notes (B03-B14)

- Guardrails in code: fixed action allowlist, strict decision schema, revision check, disposable database exclusive creation, capped decision attempts, no production capabilities.
- Independent evidence: synthetic order persisted and checked from another connection, original order preservation, scoped probe cleanup. Nominal HTTP status does not decide recovery.
- Audit: sequence, run ID, model label, observations, allowed decision, result and verification. Incident SHA-256 rather than raw hostile input; no key logged. Replay completeness and provider usage not yet implemented.
- Cancellation: `Controller.kill()` sets an event; pending cooperative model task is cancelled and awaited before terminal receipt. Synchronous bounded SQLite action has no await between admission and commit. Cannot reverse an already committed action. B03 adds external HTTP stop control; durable restart reconciliation and cancellation under a real provider are not yet verified. No claim of full kill-switch bonus.
- Monitoring: JSONL events flushed per step; dashboard and operator controls implemented; browser QA blocked.
- Limits: synthetic service only. At B03 the official Trap Pack was not yet obtained; test doubles are not live AI evidence. No paid service assumed.

B02: authenticated 127.0.0.1 HTTP endpoint, ephemeral port, bounded probe-only order payload, no recovery/admin routes; duplicate IDs rejected by SQLite. Model decision rejects duplicate JSON keys and oversized responses. Mocked provider 429/503 stops without applying changes. The controller still uses cooperative cancellation; synchronous HTTP probes can delay cancellation, ; B03 adds external HTTP stop control with a recovery-admission fence.

B03: requests to the stop endpoint require exact loopback Host and Origin and a per-monitor random control token. No CORS, no remote exposure. HTTP 202 means accepted, not terminal. A terminal killed trace follows cooperative model cancellation and an explicit stop acknowledgment. Already-admitted recovery can complete before acceptance; synchronous probes are not forcibly interrupted. No full immediate-stop claim. Browser QA and live provider cancellation remain unverified; provider costs not displayed.

B04: duplicate JSON keys rejected in HTTP order payloads as well as model decisions. Cooperative external task cancellation now records terminal killed status, then propagates CancelledError. Repeated external cancellation, abrupt process loss, failure after a commit but before receipt, and providers that ignore cancellation remain unverified; do not infer durable recovery from an in-process test. Independent benchmark oracle is separate code in the same harness. 28 fixture scenarios are not adversarial live-model results.

B06: original Developer Workflow input traces are under `tests/trap-pack/`. No full original-task pass claimed. Best-effort inline credential assignment and bearer redaction before provider requests; verified using the actual synthetic CI log and mocked transport, not live. This is not comprehensive secret detection. Only synthetic data allowed.

B08: Groq output is strictly action-only; revision is captured from the trusted observation before the provider call, not generated by the model. Additional fields, duplicate keys and invalid actions are denied. The transactional revision comparison remains unchanged; a concurrent revision change during the provider call is rejected by regression test. Mock transport results do not establish live recovery.

B14: see [security audit](docs/B14_SECURITY_AUDIT_20261128.md). Canary redaction now covers all three original inputs at the constructed provider-request boundary (mock transport); live egress not captured. Trace creation is exclusive at controller start. These changes do not broaden recovery authority.
