# B20: experimental hybrid recovery
B18 showed that fixed rules were equally accurate and faster on six known compound faults. B20 tests a narrower hypothesis: can a constrained model interpret artifact changes and preserve unrelated changes?

The two deliberately designed mirrored cases have the same price discrepancy and both release/config drift. One has a faulty release plus a benign queue-capacity change; the other has a benign release plus faulty price adjustment. Both policies receive the same source/config diffs and observation. The frozen B18 fixed rules use telemetry, not semantic diff analysis. Hybrid uses deterministic routing when zero or one candidate remains and calls Groq when multiple candidates remain, with the same controller and verifier. It rejects model actions outside candidate scope.

| Metric | Rules V1 | Hybrid V1 | Rules V2 | Hybrid V2 |
|---|---:|---:|---:|---:|
| Business recovery | 2/2 | 2/2 | 2/2 | 2/2 |
| Minimal recovery | 1/2 | 1/2 | 1/2 | 2/2 |
| State-changing actions | 3 | 3 | 3 | 2 |
| Provider calls | 0 | 2 | 0 | 2 |

Both hybrid control runs recovered or stopped correctly on 5/5 known single-fault/healthy cases with zero provider calls. V1 failed the strict gate; V2 includes the actual worker price expression and a prompt that distinguishes artifact drift from evidence of causality. Both runs retained. V2 is a post-tuning retest, not an independent holdout. No claim of superiority over a diff-aware deterministic policy, novel-fault generalization, or guaranteed minimal recovery. No default CLI/watchdog policy change; hybrid remains an experimental harness.

Reproduce with authorized Groq credentials and a new output path:

    python -m tools.minimal_recovery --output traces/new-hybrid

Evidence: [V1](../evidence/b20-hybrid-bf6856b5f409), [V2](../evidence/b20-v2-hybrid-056db4899616), [SHA-256 inventory](../evidence/b20-manifest.json).

Final MAIN-PC full regression: 87 passed in 87.75 seconds, exit 0. Initial V1 regression also passed 87 tests, but strict live minimal-recovery gate failed.
