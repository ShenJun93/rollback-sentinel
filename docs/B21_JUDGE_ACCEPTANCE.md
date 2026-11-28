# B21 judge acceptance
Fresh local clone of candidate 1224d0e with newly created Windows Python 3.13.15 venv and dependencies installed from requirements. The initial regression FAILED: the Windows venv Python redirector PID did not match the real worker PID. Fix 8268405 launches the stdlib-only worker directly using the base interpreter with site imports disabled, retaining strict PID identity checks.

Retest of that exact source in the separate clone, without Groq credentials: 87/87 regression tests in 95.90 seconds; evidence bytes and original trap bytes verified; CLI fixture performed a real worker rollback; fixture watchdog recovered two incidents. Retest elapsed 107.27 seconds (excludes initial clone/install).

With explicitly configured Groq credentials in the same QA venv: 5/5 process matrix, authenticated live kill PASS (12.783 ms from kill request start to local model cancellation, no effect), two live autonomous recoveries with one changed action each. Worker process count was zero before and after this batch. No remote inference termination or production claim. The initial failed gate is retained in the acceptance narrative.

See [acceptance receipt](../evidence/b21-acceptance/acceptance.json), [raw runs](../evidence/b21-acceptance), and [inventory](../evidence/b21-manifest.json). The GitHub Actions matrix is configured but not yet accepted at the time of this receipt.
