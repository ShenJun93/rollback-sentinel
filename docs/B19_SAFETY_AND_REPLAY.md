# B19 safety and audit replay
Based on B18 792854b. Live provider session is bounded by at most six attempts, 32 KiB per request, 128 KiB cumulative serialized request bodies and 1024 completion tokens per request. These are request bounds, not an account-level hard dollar cap. Cancellation, failures and missing usage consume attempt budget. Reported tokens are accumulated; unreported usage is unknown. Cost estimate uses configured uncached list rates (0.15/0.60 USD per million input/output tokens for GPT-OSS 120B), not actual billing. No automatic paid fallback.

## Acceptance
MAIN-PC: 82 tests passed in 96.94 seconds, exit 0. Live process matrix 5/5. Two authenticated HTTP live kill attempts PASS, no recovery effect and identical observed worker PID, revision, release and config hashes. Local cancellation latency from kill HTTP start: 5629 and 11640 microseconds. Server inference termination not proven. Fixture test also covers stop after admitted effect: effect remains recorded, no new action. Browser recovery/kill tests PASS using fixtures; recorded live receipts render reported and unknown usage correctly, no page errors or overflow at 390px. Screenshots retained locally pending visual review, not part of the manifest.

Audit reconstruction validates sequence, revisions, effects, terminal state and optional trusted source hash. Triple-fault B18 live receipt replayed three recorded decisions in a fresh owned-process sandbox with the same effects and independent business oracle PASS, no provider call. Replay is scoped to the six predefined compound cases. It does not prove arbitrary historical inputs are reproducible, or authenticity without an externally trusted hash.

Evidence: [raw receipts](../evidence/b19-live-de97e932444f), [inventory](../evidence/b19-manifest.json). Reproduce using new output directories:

    python -m tools.live_kill --backend process --output traces/new-kill
    python -m tools.audit_replay evidence/b18-v2-matched-9040487c371d/three-faults-groq.jsonl --sha256 af2b220671707474d0af4ead3e1ca4da76e63e8a4ed16ea43eca43ad6fbf5d97 --compound-case three-faults --output traces/new-replay.jsonl

No production operations or external security certification. Watchdog remains bounded; the monitor is a single-run monitor, not a watchdog-wide stop UI.
