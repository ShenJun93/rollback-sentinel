# B08 — Trusted snapshot revision binding

Owner-provided MAIN-PC transcript, run `dc1c431756c549278ba7bd1c18d3abe5`: observation revision 0; GPT-OSS 120B chose rollback_release but returned revision 1. Policy denied the action; terminal safe_stop. No action result was recorded. This demonstrates the live decision path and rejection, not successful recovery.

Change: strict action-only provider response; adapter captures observed revision before awaiting the provider. Existing SQLite compare-and-set and stop checks remain unchanged. New tests reject revision fields, duplicate action keys, invalid actions and booleans; simulate concurrent revision change during the request and verify the action is rejected. No provider API call made in sandbox.

Sandbox regression: 48 passed. Live re-test pending.
