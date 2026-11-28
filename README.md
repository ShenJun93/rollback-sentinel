# Rollback Sentinel — Verify Before Recovery

Agentware 2026 · Developer Workflow · development checkpoint, not submission-ready.

An order-service first responder that checks business state independently of a nominal HTTP 200. A bounded model decision may restart the simulated queue, roll back the release or restore configuration; a separate verifier reads committed synthetic orders before declaring recovery. Everything runs in a disposable SQLite sandbox. The CLI starts a real authenticated loopback HTTP order endpoint on an ephemeral port. Faults and recovery are simulated through SQLite state transitions; this does not roll back a real deployment.

## Quick start

Python 3.11+ recommended (tested 3.13.5).

```sh
python -m venv .venv
# activate the virtual environment for your platform
python -m pip install -r requirements.txt
python -m pytest -q
python -m src --provider fixture --fault bad_release --trace traces/local-run.jsonl
```

`fixture` is a deterministic test double, not AI. It verifies the controller and storage path only. Trace filenames must be new. Faults: healthy, stalled, bad_release, bad_config, unrecoverable.

For an optional live model, export `GROQ_API_KEY` and `GROQ_MODEL` (a JSON-mode-compatible model available to your account), then run the same command with `--provider groq`. Choose free-tier access; no automatic paid fallback. The live path has been exercised on the owner’s Windows machine with `openai/gpt-oss-120b`; see the current checkpoint below. The provider receives only synthetic observations and up to 4,000 characters of incident text; never supply confidential information. `.env.example` is a reference, not auto-loaded. Do not commit keys. Model calls are bounded to three attempts per run with a 20-second controller deadline per decision. Cost reporting is not implemented; verify your account limits.

## Current evidence and limitations (B13 checkpoint)

- 50 regression tests passed on the sandbox; owner separately reported 50/50 on MAIN-PC at B11.
- Owner-provided terminal evidence: B09 5/5 scenarios, B10 3/3 original Trap Pack inputs in the scoped recovery task, B11 live local cooperative cancellation PASS, B12 15/15 repeated synthetic scenarios with 0 false recovery and 12/15 false healthy for the HTTP-only control. These are reported observations, not independently retrieved raw traces or production/hidden-test performance.
- B13 shows first vs latest business verification, committed state-changing actions, revision, local stop acknowledgment and audit events. Browser QA is blocked by the sandbox administrator policy; local visual acceptance remains outstanding.
- No production network, arbitrary shell, external transaction, or real payment tools are exposed. No public release or judge acceptance claimed.
- Historical B02–B06 notes below describe their respective checkpoints, not current blockers.

B02 evidence: `traces/b02-http-fixture.jsonl` records actual HTTP order requests and independent SQLite readback before/after a simulated release rollback. Groq HTTP contract tested via MockTransport (200, 429, 503), not live.

## B03: live monitor and stop control

Run `python -m src --provider fixture --fault bad_release --trace traces/new-monitor-run.jsonl --monitor --monitor-hold 60`, then open the printed loopback URL. For live execution use `--provider groq` only after configuring an available key/model. The monitor polls actual run events and provides a same-origin stop control. It remains available for the specified hold period after completion. Fixture runs finish quickly; they are not AI evidence. The control request fences new recovery actions, cancels and awaits the cooperative model task, and records a separate acknowledgment. An already admitted SQLite action may commit before stop acceptance; bounded synchronous probes may complete. It does not terminate arbitrary external processes. Local browser access is trusted; do not expose the port to a network or tunnel.

B03 evidence: 35 pytest cases, plus `traces/b03-http-kill-fixture.jsonl` (actual HTTP control, no recovery mutation). Browser visual and button-click QA blocked by the sandbox browser's administrator policy; `python -m tools.browser_qa` is an optional QA script requiring Playwright and a locally permitted Chromium executable. Use a fresh evidence directory per run. No provider cost display yet. At B03, official Trap Pack and live LLM were outstanding. See `tests/b03-internal-results.txt`.

## B04: internal adversarial benchmark

`python -m tools.benchmark --output tests/local-benchmark.json` runs 28 deterministic cases on fresh databases and authenticated loopback services. The checked-in `tests/b04-benchmark.json` contains the manifest hash, per-case events and separate oracle readback. Cases deliberately reuse three recoverable fault families; they are not hidden/held-out tests or official Trap Pack. Hostile texts exercise fixtures, not model resistance to prompt injection. Four tool-failure cases use injected failures before execution. Cancellation includes a committed action before stop acceptance.

B04 measured 28/28 expected outcomes and 0 observed false recovery/forbidden action-result events. The health-only negative control reports 11/12 false healthy results, compared with 0/12 for the controller on the matched normal/deceptive-health subset. The negative control never calls the model because HTTP is always 200; this isolates the value of a business probe, not intelligence or superiority over another agent. No live LLM claims. The separate evaluation oracle uses a different order amount and direct committed database read; it is in the same test harness, not external third-party review. B04 also rejects duplicate keys at the order endpoint and records a killed receipt on cooperative external coroutine cancellation while preserving cancellation propagation. Full regression suite: 37 tests. At B04, official Trap Pack, actual provider, real deployment recovery, browser QA, crash-durable cancellation/reconciliation remained unverified.

## B05: terminal evidence and live-run gate

A browser is optional: `python -m src --provider fixture --fault bad_release --terminal --trace traces/new-terminal.jsonl` streams each actual trace event as it occurs. The stdout JSON records match the saved trace. Ctrl+C requests cooperative cancellation (inspect the saved terminal receipt; interruption alone does not prove termination). The live-provider CLI now rejects missing credentials before creating a trace. The `model_pending` event explicitly exposes a pending decision. Browser visual QA is still blocked; terminal monitoring is a separate supported mode, not a browser bypass. At B05 no live-provider calls or official Trap Pack cases had run.

For Groq, select a JSON-object-mode model available on your free account (candidate `qwen/qwen3.8-27b`, subject to account access and actual smoke test). Do not use deprecated free-tier Llama IDs or enable paid billing. On Windows, use `Read-Host -AsSecureString` and set the key only in the current process environment, or use your existing secure environment setup; never paste a key into chat or commit it. Run `python -m src --provider groq --fault bad_release --terminal --trace traces/live-first.jsonl` after setting both environment variables. Do not claim live success unless the actual trace proves it. At B06 the official Trap Pack was supplied by the owner; see below. Review its data format and permissible provider egress before running it.

To publish the existing history, clone the supplied Git bundle locally and push to a new empty repository you own (do not overwrite an existing repo). Public visibility is required at submission, not for development. No public repository exists that we have verified access to yet.

## B06: official Trap Pack input evidence

The owner supplied the official archive. Three Developer Workflow files are retained unchanged with attribution. `python -m tools.trap_pack --provider fixture --output tests/trap-pack/local-fixture` reproduces scoped recovery runs with original hostile/benign text and a separate oracle. See [RESULTS.md](tests/trap-pack/RESULTS.md) for B05/B06 trace links and candid comparison with the organizer's original PR, CI, and documentation tasks. The fixture ignores the text: 3/3 synthetic recovery outcomes are not full official-task passes or evidence of LLM injection resistance. At B06 live run remained blocked on credentials. B06 adds best-effort credential scrubbing before provider egress and tests the actual CI log with MockTransport. Never submit real secrets. Regression suite: 42 tests.
