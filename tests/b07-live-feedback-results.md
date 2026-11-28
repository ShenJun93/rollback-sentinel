# B07 — Live feedback contract (2026-11-28)

Owner-provided PowerShell transcript, run `f866da205cf441f99a63610acf5b8598`, MAIN-PC: live GPT-OSS 120B configuration returned two `restart` decisions. First action was a no-op, second was blocked; terminal `safe_stop`. This is evidence of live provider response and safe stop, not successful recovery. Exact local patch bytes were not independently retrieved.

Source change: GPT-OSS compatible parameters; pass independent business verification, prior action results and remaining actions to the model; explain action semantics without exposing sandbox fault labels. Existing duplicate-action fence remains intact. Regression test uses mocked transport to check feedback after a no-op, not live model performance.

Sandbox regression: 43 passed. Live recovery and official inputs remain pending on MAIN-PC. No paid calls made from sandbox.
