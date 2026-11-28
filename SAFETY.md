# Safety (B03 checkpoint)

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
