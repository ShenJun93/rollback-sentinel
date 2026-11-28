# B17 autonomous watchdog
Based on B16 d9de40d. Bounded periodic independent business probes on a running owned child process. The test harness injects faults separately, after healthy checks. The watchdog receives no fault name and opens a fresh controller for each detected incident. It resumes probes after verified recovery; stops on escalation or budget exhaustion. Default two incidents, bounded checks and polling interval. Healthy probes do not invoke the model.

## Evidence
MAIN-PC final regression: 68 passed in 59.61s. Live GPT-OSS 120B three scenarios after hardening: two consecutive recoveries (one changed action each), missing dependency escalates (zero changed actions), eight healthy probes (zero incidents). Prior three scenarios retained: the original escalation oracle was too weak and missed an unnecessary worker restart. B17 v2 adds deterministic dependency admission fencing and requires zero changed actions in the unrecoverable case. The separate integration test denies all three recovery actions when a dependency is absent and checks unchanged observed state. The local pending-model cancellation test confirms no action and unchanged state. The older evidence is not counted as strict-pass evidence.
Evidence folders: b17-escalate-3dc7a1168b8c, b17-healthy-3dee0d2882e7, b17-two-incidents-982f040ffd95, b17-v2-two-incidents-668e082a8615, b17-v2-escalate-926d8cf71a2e, b17-v2-healthy-cb43707fdb4e. See [inventory](../evidence/b17-manifest.json).

## Reproduce
python -m tools.watchdog_demo --provider fixture --scenario two-incidents --output traces/new-watch
Use --provider groq for live testing after configuring authorized credentials. Other scenarios: escalate, healthy.

## Limits
Finite observation window on deliberately injected faults and synthetic business data. No daemon service, real production fault diagnosis, external dependency recovery, or long-duration soak test. Watchdog stop is an event-loop-local operation; no dedicated live browser stop control for the watchdog yet. Process recovery remains non-atomic across OS/files and DB; an already-admitted action may complete before cancellation. No production authorization.
