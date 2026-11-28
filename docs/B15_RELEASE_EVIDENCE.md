# B15 release evidence inventory — 2026-11-28

MAIN-PC source compared with Git commit `5183bc3`: all 20 Python source/tool/test files and dashboard HTML (20 total) match SHA-256 byte-for-byte. README matched; SAFETY.md requires synchronization from canonical Git. MAIN-PC is a ZIP-extracted directory, not a Git repository. Preserve canonical history via bundle, then import live evidence in a separate clone. Do not commit `.env`.

## Direct MAIN-PC audit

WAG process `proc_b0784365-21f4-48a5-984c-39ea9423cfa1` exit 0: 48 JSON/JSONL files parsed; checked trace sequence, single run ID and terminal record. Actual configured Groq key and common Groq/GitHub token patterns had zero matches in those files. This is a limited scan, not a general secret certification. 44 event traces: 24 verified recovery, 4 already healthy, 9 safe stop, 3 killed, 4 failure unknown. These include fixtures, exploratory failures and repeated tests; they are **not** one success-rate denominator.

| Evidence | MAIN-PC relative path |
|---|---|
| B09 five live scenarios | `traces/b09-*.jsonl` |
| B10 original and accidental trace-input runs | `traces/b10-*.jsonl` |
| B11 live kill | `traces/b11-20261128-085311/` |
| B12 repeated matrix | `traces/b12-20261128-085516/` |
| B13 dashboard fixture and live traces/screenshots | `evidence/` |
| B14 scoped live trap rerun | `traces/b14-traps-2f6f3eb270bf/` |
| Earlier failed provider and reasoning trials | `traces/diagnostic-*.jsonl`, `traces/live-*.jsonl` |

The raw receipts are not yet imported into this Git commit. Include both unsuccessful and successful traces when importing. Screenshots require human visual review before publication. No secret environment files, caches, databases, credentials, answer keys or answer manifests. The organizer permits redistribution of input files under CC BY 4.0 with credit to Agentware 2026 Trap Pack, Hackathon Raptors.

Release gate: verify Git bundle, clone separately, import and scan explicit evidence paths, rerun tests, confirm clean Git and only then publish. GitHub CLI was authenticated as ShenJun93, target repo did not resolve at preflight. No public release claimed.

## Release import (MAIN-PC)

Canonical B15 bundle verified and cloned to a separate directory. All 20 source/tool/test/dashboard files match the tested installation after LF normalization; original trap inputs match byte-for-byte. Windows checkout originally used CRLF; .gitattributes now protects exact evidence bytes and original inputs. A limited scan of 94 historical Git blobs found no actual configured Groq key, common Groq/GitHub token pattern, or prohibited answer filename. Imported all 48 original JSON/JSONL files to [evidence/main-pc](../evidence/main-pc) with [SHA-256 inventory](../evidence/main-pc/MANIFEST.json), including unsuccessful exploratory runs. Screenshots are not included until visual review. No change to recovery logic.
