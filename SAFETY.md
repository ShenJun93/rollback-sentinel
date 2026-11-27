# Safety (B01 checkpoint)

- Guardrails in code: fixed action allowlist, strict decision schema, revision check, disposable database exclusive creation, capped decision attempts, no production capabilities.
- Independent evidence: synthetic order persisted and checked from another connection, original order preservation, scoped probe cleanup. Nominal HTTP status does not decide recovery.
- Audit: sequence, run ID, model label, observations, allowed decision, result and verification. Incident SHA-256 rather than raw hostile input; no key logged. Replay completeness and provider usage not yet implemented.
- Cancellation: `Controller.kill()` sets an event; pending cooperative model task is cancelled and awaited before terminal receipt. Synchronous bounded SQLite action has no await between admission and commit. Cannot reverse an already committed action. External kill control, durable restart reconciliation and cancellation under a real provider not yet verified. No claim of full kill-switch bonus.
- Monitoring: JSONL events flushed per step; dashboard and operator controls remain pending.
- Limits: synthetic service only. Official Trap Pack not yet obtained; test doubles are not live AI evidence. No paid service assumed.
