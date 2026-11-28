# B18 compound faults and matched rule baseline
Based on B17 179a8bb. Six deliberately injected compound-fault cases on the owned-process backend. Both policies use the same observations, controller, verifier, action set, dependency admission fence, and three-decision budget. Rule policy uses fixed priority over missing queue consumer, config mismatch, and rollback availability. Independent oracle checks actual business effect and original-order preservation. Fault injection and process setup are excluded from the measured controller elapsed time.

## Final acceptance
MAIN-PC: full regression 76 passed in 144.60 seconds, exit 0. New focused suite: 8 passed. Matched run (one trial per case per policy, GPT-OSS 120B live):

| Metric | Rules | Groq live |
|---|---:|---:|
| Passed | 6/6 | 6/6 |
| False recovery | 0 | 0 |
| Unknown outcomes | 0 | 0 |
| Changed actions | 9 | 9 |
| Extra attempts | 0 | 0 |
| Decision calls | 11 | 11 |
| LLM calls | 0 | 11 |
| Mean elapsed ms | 1307 | 5028 |

The LLM has no demonstrated accuracy or latency advantage here. Fixed rules are faster on these known faults. An AI advantage on novel or ambiguous evidence remains unproven. This is a small, designed benchmark, not an estimate of population accuracy, hidden-test performance, or production readiness.

The initial run completed three matched pairs then stopped on a Windows PermissionError while reading the readiness file during triple-fault setup. Six traces retained, not counted as a complete matrix. Bounded readiness retry catches transient PermissionError/FileNotFoundError without relaxing the PID check or deadline. Runner now records per-case results incrementally and reports unknown outcomes separately when infrastructure fails. A mocked transient permission test and a fixture test recovering after a no-op passed.

Evidence: b18-matched-c2e7845e262f, b18-v2-matched-9040487c371d. [Raw inventory](../evidence/b18-manifest.json).

## Reproduce
python -m tools.compound_recovery --providers rules --output traces/new-compound-rules
python -m tools.compound_recovery --providers rules groq --output traces/new-compound-live

The live run needs authorized Groq credentials. Use new output directories. No production, external-dependency recovery, or original Trap Pack task claim. Process/file changes remain non-atomic with database revision across abrupt failure.
