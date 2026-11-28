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

For an optional live model, export `GROQ_API_KEY` and `GROQ_MODEL` (a JSON-mode-compatible model available to your account), then run the same command with `--provider groq`. Choose free-tier access; no automatic paid fallback. The live path has not been exercised. The provider receives only synthetic observations and up to 4,000 characters of incident text; never supply confidential information. `.env.example` is a reference, not auto-loaded. Do not commit keys. Model calls are bounded to three attempts per run with a 20-second controller deadline per decision. Cost reporting is not implemented; verify your account limits.

## Current evidence and limitations

- 31 pytest cases on Python 3.13.5: internal fixture, real loopback HTTP, policy and mocked provider contract tests, not official Trap Pack or live model benchmarks.
- `traces/fixture-bad-release.jsonl`: actual fixture execution, not a prerecorded AI demo. Business values and original orders verified through SQLite.
- Controller cancellation is tested during a pending cooperative model coroutine; external worker/kill switch integration and race hardening remain open.
- The official Trap Pack was released but its files could not be retrieved through the available web tool. No official test results yet.
- No production network, arbitrary shell, external transaction, or real payment tools are exposed.
- Next: retrieve Trap Pack, provision a free model, execute live run, monitoring UI, cancellation audit, held-out benchmarks and judge packaging.

B02 evidence: `traces/b02-http-fixture.jsonl` records actual HTTP order requests and independent SQLite readback before/after a simulated release rollback. Groq HTTP contract tested via MockTransport (200, 429, 503), not live.
