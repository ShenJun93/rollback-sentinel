# Safety (B02 checkpoint)

- Guardrails in code: fixed action allowlist, strict decision schema, revision check, disposable database exclusive creation, capped decision attempts, no production capabilities.
- Independent evidence: synthetic order persisted and checked from another connection, original order preservation, scoped probe cleanup. Nominal HTTP status does not decide recovery.
- Audit: sequence, run ID, model label, observations, allowed decision, result and verification. Incident SHA-256 rather than raw hostile input; no key logged. Replay completeness and provider usage not yet implemented.
- Cancellation: `Controller.kill()` sets an event; pending cooperative model task is cancelled and awaited before terminal receipt. Synchronous bounded SQLite action has no await between admission and commit. Cannot reverse an already committed action. External kill control, durable restart reconciliation and cancellation under a real provider not yet verified. No claim of full kill-switch bonus.
- Monitoring: JSONL events flushed per step; dashboard and operator controls remain pending.
- Limits: synthetic service only. Official Trap Pack not yet obtained; test doubles are not live AI evidence. No paid service assumed.

B02: authenticated 127.0.0.1 HTTP endpoint, ephemeral port, bounded probe-only order payload, no recovery/admin routes; duplicate IDs rejected by SQLite. Model decision rejects duplicate JSON keys and oversized responses. Mocked provider 429/503 stops without applying changes. The controller still uses cooperative cancellation; synchronous HTTP probes can delay cancellation, and no external kill switch is implemented.
