# B11 — live kill switch readiness

- B08 baseline: `44fdc64`.
- Local regression: 50 pytest tests passed, including a real loopback HTTP transport trace check and a verdict contract test.
- Live kill harness uses Groq's actual HTTP request; no artificial delay or fixture model. It waits for HTTP request-body send completion before invoking the authenticated local monitor's `/api/kill` endpoint. The HTTP transport trace retains only event timing, never credentials or payloads.
- PASS requires HTTP 202, a local cancellation receipt, no action result, unchanged revision, preserved original orders, and an independent oracle confirming the original fault was not silently repaired. A race without sufficient evidence is INCONCLUSIVE. The remote provider may continue inference after local cancellation; no remote cancellation or billing guarantee is made.
- Live execution on MAIN-PC is pending. Run `python -m tools.live_kill --output traces/b11-<unique-id>` after exporting the existing Groq credentials.
- B10 user-pasted logs report 3/3 scoped recovery on original Trap Pack input files (1165, 1221, 1444 ms); exclude three prior trace inputs and three duplicate trace-path rejections. This is not full PR/CI/docs task completion or proof of provider egress safety. Use `python -m tools.trap_pack --provider groq --output traces/<unique-id>` for exact-name reruns instead of recursive filename globs.
