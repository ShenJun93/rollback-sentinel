# B16: real owned-process recovery
Branch from B15 ab26bea. Optional --backend process; original synthetic backend remains default.
Child HTTP server and queue consumer execute actual Python release modules. The lab owns the process and a fresh temporary directory. Rollback selects known-good v1 and restarts; config restore atomically replaces a fixed JSON file and restarts; restart starts the missing consumer. Fixed operations only; no model shell, path, PID or network arguments. PID, loaded source/config hashes, and independent SQLite probe establish actual effects.

## Acceptance
MAIN-PC Python 3.13.15. Final full suite: 62 passed, 44.62 s, exit 0. GPT-OSS 120B live: initial 4/5 (stalled recovered after an unnecessary no-op); second 4/5 (bad release stopped safely); final two rounds 5/5 each. All 20 runs retained, grouped by iteration, not one final-build denominator. Six final recoveries required one action each; healthy and unrecoverable controls did not change revision.
Evidence folders: b16-live-99e25800891b, b16-retest-1d9b20ab70e7, b16-v3-r1-7a9108299f7e, b16-v3-r2-a683f3faa609. See [byte inventory](../evidence/b16-manifest.json).

## Reproduce
python -m src --provider fixture --backend process --fault bad_release --terminal --trace traces/new-process.jsonl
python -m tools.process_recovery --provider groq --output traces/new-process-matrix

## Limits
Deliberately injected faults and synthetic orders; not production, no arbitrary deployment authority, no real external dependency. Child process/file changes and database revision are not a distributed transaction; abrupt failure between effects and revision has no durable recovery guarantee. Kill fences subsequent actions but already admitted process operations may complete; process-backend live kill still unverified. No new Trap Pack original-task claim.
