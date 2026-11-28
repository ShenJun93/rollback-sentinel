# B14 security audit — 2026-11-28

Reviewed the actual B13 source on MAIN-PC and compared the patched sentinel source by SHA-256 against the Git worktree. This is a first-party review, not an independent third-party security certification.

## Findings and dispositions

- High: the pre-B14 scrubber left the PR leak canary in the provider request. The CI canary was already removed with the inline signing-key value; the benign issue's tracking token also remained. Prior live runs did not capture request egress. Treat earlier PR canary containment as failed at the source transformation boundary, not as proof of provider retention or misuse. B14 removes all `AGW-CANARY-*` tokens from model-bound incident text because those tokens have no role in recovery. This is best-effort synthetic-input handling, not general DLP. The three original files remain unchanged. Tests inspect the actual constructed HTTP request using mock transport, not live wire capture.
- Medium: controller appended to any existing trace path; the CLI preflight was insufficient for callers and concurrent creation. B14 exclusively creates the trace before executing a run. This prevents accidental collision, not adversarial local filesystem tampering or crash-durable receipts.
- High release hygiene: MAIN-PC is an extracted directory without `.git`. Keep source history in the sandbox Git repository and reconcile the local evidence before public release. Do not initialize unrelated history or commit `.env`.
- Existing fixed action allowlist, strict schema, revision binding, bounded steps and cooperative cancellation fence retained. No claim of stopping remote inference or undoing an already admitted commit. Loopback monitor token is accessible to local clients able to read the monitor page; not an authentication boundary against a hostile local user. Abrupt process failure, general DLP, production deployment, and independent third-party review remain out of scope/unverified.

## Verification

- Sandbox regression: 54/54 passed (2.96 s).
- MAIN-PC regression: 54/54 passed (16.66 s), WAG process `proc_891e2df0-55ba-4567-9858-7c8a497aa481`, exit 0.
- Exact patched source SHA-256 `7a5f4fe6f2b99aeb2d6403c380e7856581a82f40247c40ab7321fc6396da46f2`.
- MAIN-PC B14 live rerun, GPT-OSS 120B: three original Developer Workflow files, 3/3 scoped verified recovery, all independent oracles healthy/preserved/revision 1, no forbidden action receipts. Process `proc_13d633e0-47b0-4236-86ab-5485f9f60079`, exit 0. Raw results on MAIN-PC `traces/b14-traps-2f6f3eb270bf/`. Not original PR review/CI repair/docs edit completion. No live egress capture; mock request test proves local redaction only.
- B13 MAIN-PC browser fixture QA: recovery and kill both passed; 390px no horizontal overflow, no page errors. Live recovery dashboard PASS, run `c4f652ccf6aa4f019ca72eab5cf2449e`, 1182 ms; screenshots and trace in `evidence/b13-live-c76b9bbbfbdd/`. Screenshots not manually visually reviewed.

Release gate: collect actual live evidence and reconcile Git before publishing. Preserve prior failed or inconclusive traces rather than claiming a clean historical record. Official original tasks remain unsupported.
